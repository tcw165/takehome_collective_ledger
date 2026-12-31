"""Ledger tools the money guide calls. Each tool reads the ledger HTTP API."""

import json

from agents_platform.clients.ledger_api.protocol import LedgerApi


class LedgerTools:
    """Tool implementations bound to one ledger API client."""

    def __init__(self, *, ledger_api: LedgerApi) -> None:
        self._ledger_api = ledger_api

    def list_transactions(
        self,
        *,
        limit: int = 20,
        cursor: str | None = None,
        category: str | None = None,
        posted_from: str | None = None,
        posted_to: str | None = None,
        account_id: str | None = None,
        status: str | None = None,
    ) -> str:
        """List one page of the user's transactions.

        Pass ``limit`` and ``cursor``. Filter by category, posted dates,
        account, or status when the user asks for a slice of the ledger.
        """
        categories = [] if category is None or category == "uncategorized" else [category]
        include_uncategorized = category == "uncategorized"
        page = self._ledger_api.list_transactions(
            limit=limit,
            cursor=cursor,
            categories=categories,
            include_uncategorized=include_uncategorized,
            posted_from=posted_from,
            posted_to=posted_to,
            account_id=account_id,
            status=status,
        )
        return json.dumps(page)

    def month_summary(self, *, month: str) -> str:
        """Return trusted income, spend, and unsettled counts for a month.

        ``month`` is ``YYYY-MM``. Pending and uncategorized rows stay out of
        the trusted totals.
        """
        return json.dumps(self._ledger_api.month_summary(month=month))

    def unsettled_inbox(self, *, limit: int = 100, cursor: str | None = None) -> str:
        """List pending or uncategorized rows.

        Pass ``limit`` and ``cursor``. These rows stay visible and stay out
        of trusted month totals until the user settles them.
        """
        page = self._ledger_api.list_transactions(
            limit=limit,
            cursor=cursor,
            categories=[],
            include_uncategorized=False,
            posted_from=None,
            posted_to=None,
            account_id=None,
            status=None,
        )
        rows = page.get("transactions")
        if not isinstance(rows, list):
            raise TypeError("transactions page is missing rows")
        inbox = [
            row
            for row in rows
            if isinstance(row, dict)
            and (row.get("status") == "pending" or row.get("category") is None)
        ]
        return json.dumps(
            {
                "transactions": inbox,
                "next_cursor": page.get("next_cursor"),
            }
        )

    def recategorize(self, *, transaction_id: str, category: str | None) -> str:
        """Set a transaction category through the ledger API.

        The ledger API writes Ledgerly, then stores the updated row.
        ``None`` clears the category back to uncategorized.
        """
        return json.dumps(
            self._ledger_api.recategorize(
                transaction_id=transaction_id,
                category=category,
            )
        )

    def set_business_purpose(
        self,
        *,
        transaction_id: str,
        business_purpose: str,
    ) -> str:
        """Mark a transaction as business, personal, or unknown purpose."""
        return json.dumps(
            self._ledger_api.set_business_purpose(
                transaction_id=transaction_id,
                business_purpose=business_purpose,
            )
        )

    def safe_to_spend(self, *, month: str) -> str:
        """Return flow-based safe-to-spend for a month, with caveats.

        Ledgerly has no balances, so the number is a flow estimate.
        """
        return json.dumps(self._ledger_api.safe_to_spend(month=month))

    def openai_tools(self) -> list[dict[str, object]]:
        """OpenAI tool specs built from the tool docstrings."""
        return [
            _tool_spec(
                name="list_transactions",
                description=self.list_transactions.__doc__ or "",
                properties={
                    "limit": {"type": "integer"},
                    "cursor": {"type": "string"},
                    "category": {"type": "string"},
                    "posted_from": {"type": "string"},
                    "posted_to": {"type": "string"},
                    "account_id": {"type": "string"},
                    "status": {"type": "string"},
                },
            ),
            _tool_spec(
                name="month_summary",
                description=self.month_summary.__doc__ or "",
                properties={"month": {"type": "string"}},
                required=["month"],
            ),
            _tool_spec(
                name="unsettled_inbox",
                description=self.unsettled_inbox.__doc__ or "",
                properties={
                    "limit": {"type": "integer"},
                    "cursor": {"type": "string"},
                },
            ),
            _tool_spec(
                name="recategorize",
                description=self.recategorize.__doc__ or "",
                properties={
                    "transaction_id": {"type": "string"},
                    "category": {"type": "string"},
                },
                required=["transaction_id", "category"],
            ),
            _tool_spec(
                name="set_business_purpose",
                description=self.set_business_purpose.__doc__ or "",
                properties={
                    "transaction_id": {"type": "string"},
                    "business_purpose": {"type": "string"},
                },
                required=["transaction_id", "business_purpose"],
            ),
            _tool_spec(
                name="safe_to_spend",
                description=self.safe_to_spend.__doc__ or "",
                properties={"month": {"type": "string"}},
                required=["month"],
            ),
        ]

    def call(self, *, name: str, arguments: dict[str, object]) -> str:
        """Dispatch one named tool with JSON arguments."""
        if name == "list_transactions":
            return self.list_transactions(
                limit=int(arguments.get("limit", 20)),
                cursor=_optional_str(arguments.get("cursor")),
                category=_optional_str(arguments.get("category")),
                posted_from=_optional_str(arguments.get("posted_from")),
                posted_to=_optional_str(arguments.get("posted_to")),
                account_id=_optional_str(arguments.get("account_id")),
                status=_optional_str(arguments.get("status")),
            )
        if name == "month_summary":
            return self.month_summary(month=str(arguments["month"]))
        if name == "unsettled_inbox":
            return self.unsettled_inbox(
                limit=int(arguments.get("limit", 100)),
                cursor=_optional_str(arguments.get("cursor")),
            )
        if name == "recategorize":
            return self.recategorize(
                transaction_id=str(arguments["transaction_id"]),
                category=(
                    None
                    if arguments.get("category") in (None, "", "uncategorized")
                    else str(arguments["category"])
                ),
            )
        if name == "set_business_purpose":
            return self.set_business_purpose(
                transaction_id=str(arguments["transaction_id"]),
                business_purpose=str(arguments["business_purpose"]),
            )
        if name == "safe_to_spend":
            return self.safe_to_spend(month=str(arguments["month"]))
        raise ValueError(f"unknown tool {name}")


def provide_ledger_tools(*, ledger_api: LedgerApi) -> LedgerTools:
    """Ledger tools for this ledger API client."""
    return LedgerTools(ledger_api=ledger_api)


def _optional_str(value: object) -> str | None:
    if value is None or value == "":
        return None
    return str(value)


def _tool_spec(
    *,
    name: str,
    description: str,
    properties: dict[str, object],
    required: list[str] | None = None,
) -> dict[str, object]:
    parameters: dict[str, object] = {
        "type": "object",
        "properties": properties,
    }
    if required:
        parameters["required"] = required
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description.strip(),
            "parameters": parameters,
        },
    }
