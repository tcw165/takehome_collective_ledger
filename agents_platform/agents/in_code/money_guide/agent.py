"""Money guide agent. Uses OpenAI when a key is present, otherwise a stub."""

import json
import re
from pathlib import Path
from typing import override

from agents_platform.agent_runner.protocol import AgentRunner
from agents_platform.agent_tools.ledger_tools.ledger_tools import LedgerTools
from agents_platform.clients.openai.protocol import OpenAiChat

_CATEGORIES = ("meals", "income", "software", "travel")
_TXN_ID = re.compile(r"txn_\d+")
_MONTH = re.compile(r"20\d{2}-\d{2}")


def load_money_guide_prompt() -> str:
    """Read the money guide prompt from disk."""
    path = Path(__file__).resolve().parent / "prompts" / "money_guide.md"
    return path.read_text(encoding="utf-8")


class StubMoneyGuide(AgentRunner):
    """Answers from ledger tools without calling a model."""

    def __init__(self, *, ledger_tools: LedgerTools) -> None:
        self._ledger_tools = ledger_tools

    @override
    def run_turn(self, *, user_text: str) -> str:
        month = _month_from(user_text)
        lowered = user_text.lower()
        recategorize = _recategorize_from(user_text)
        if recategorize is not None:
            transaction_id, category = recategorize
            updated = json.loads(
                self._ledger_tools.recategorize(
                    transaction_id=transaction_id,
                    category=category,
                )
            )
            merchant = updated.get("merchant", transaction_id)
            return (
                f"I recategorized {merchant} ({transaction_id}) as {category}. "
                "The transactions list and month summary now use that category."
            )
        if "purpose" in lowered and _TXN_ID.search(user_text):
            transaction_id = _TXN_ID.search(user_text).group(0)  # type: ignore[union-attr]
            purpose = "business" if "business" in lowered else "personal"
            if "unknown" in lowered:
                purpose = "unknown"
            updated = json.loads(
                self._ledger_tools.set_business_purpose(
                    transaction_id=transaction_id,
                    business_purpose=purpose,
                )
            )
            return (
                f"I marked {updated.get('merchant', transaction_id)} as {purpose}."
            )
        if "safe" in lowered:
            body = json.loads(self._ledger_tools.safe_to_spend(month=month))
            caveats = "; ".join(str(item) for item in body.get("caveats", []))
            return (
                f"For {month}, safe to spend is {_dollars(body['safe_to_spend_cents'])}. "
                f"Income is {_dollars(body['income_cents'])} and trusted spend is "
                f"{_dollars(body['spend_cents'])}. {caveats}"
            )
        if any(word in lowered for word in ("unsettled", "inbox", "pending", "uncategorized")):
            body = json.loads(self._ledger_tools.unsettled_inbox())
            rows = body.get("transactions", [])
            if not rows:
                return "Nothing is waiting in the unsettled inbox."
            lines = [
                f"{row.get('merchant')} ({row.get('id')}) is {row.get('status')}"
                f" and {row.get('category') or 'uncategorized'}."
                for row in rows
                if isinstance(row, dict)
            ]
            return "Unsettled rows: " + " ".join(lines)
        body = json.loads(self._ledger_tools.month_summary(month=month))
        unsettled = body.get("unsettled", {})
        return (
            f"October summary for {month}: income {_dollars(body['income_cents'])}, "
            f"trusted spend {_dollars(body['spend_cents'])}. "
            f"Unsettled pending {unsettled.get('pending_count', 0)}, "
            f"uncategorized {unsettled.get('uncategorized_count', 0)}."
        )


class MoneyGuideAgent(AgentRunner):
    """Runs the money guide prompt against OpenAI with ledger tools."""

    def __init__(
        self,
        *,
        ledger_tools: LedgerTools,
        openai_chat: OpenAiChat,
        prompt: str,
    ) -> None:
        self._ledger_tools = ledger_tools
        self._openai_chat = openai_chat
        self._prompt = prompt

    @override
    def run_turn(self, *, user_text: str) -> str:
        messages: list[dict[str, object]] = [
            {"role": "system", "content": self._prompt},
            {"role": "user", "content": user_text},
        ]
        tools = self._ledger_tools.openai_tools()
        for _ in range(8):
            message = self._openai_chat.complete(messages=messages, tools=tools)
            tool_calls = message.get("tool_calls")
            if isinstance(tool_calls, list) and tool_calls:
                messages.append(message)
                for call in tool_calls:
                    if not isinstance(call, dict):
                        continue
                    function = call.get("function")
                    if not isinstance(function, dict):
                        continue
                    name = str(function.get("name", ""))
                    raw_args = function.get("arguments") or "{}"
                    arguments = json.loads(raw_args) if isinstance(raw_args, str) else {}
                    if not isinstance(arguments, dict):
                        arguments = {}
                    try:
                        result = self._ledger_tools.call(
                            name=name,
                            arguments=arguments,
                        )
                    except Exception as error:
                        result = json.dumps({"error": str(error)})
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": call.get("id"),
                            "content": result,
                        }
                    )
                continue
            content = message.get("content")
            if isinstance(content, str) and content.strip():
                return content
            return "I could not read a reply from the model."
        return "I stopped after too many tool calls."


def provide_money_guide(
    *,
    ledger_tools: LedgerTools,
    openai_chat: OpenAiChat | None,
) -> AgentRunner:
    """The live money guide when OpenAI is configured, otherwise the stub."""
    if openai_chat is None:
        return StubMoneyGuide(ledger_tools=ledger_tools)
    return MoneyGuideAgent(
        ledger_tools=ledger_tools,
        openai_chat=openai_chat,
        prompt=load_money_guide_prompt(),
    )


def _month_from(user_text: str) -> str:
    match = _MONTH.search(user_text)
    if match is None:
        return "2026-10"
    return match.group(0)


def _recategorize_from(user_text: str) -> tuple[str, str] | None:
    lowered = user_text.lower()
    if "recategor" not in lowered and "categor" not in lowered:
        return None
    txn_match = _TXN_ID.search(user_text)
    category = next((value for value in _CATEGORIES if value in lowered), None)
    if txn_match is None or category is None:
        return None
    return txn_match.group(0), category


def _dollars(cents: object) -> str:
    amount = int(cents)
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount) / 100:.2f}"
