"""Store-backed money query implementation."""

from typing import override

from models.account_month.account_month import AccountMonth
from models.business_purpose.business_purpose import BusinessPurpose
from models.category.category import Category
from models.direction.direction import Direction
from models.ledger_transaction.ledger_transaction import LedgerTransaction
from ledger_api.money.money_query.protocol import MoneyQuery
from models.month_summary.month_summary import CategorySpend, MonthSummary, parse_month
from models.repeat_series.repeat_series import RepeatSeries
from models.safe_to_spend.safe_to_spend import SafeToSpend
from ledger_api.stores.account_store.protocol import AccountStore
from ledger_api.stores.transaction_store.protocol import TransactionStore
from models.transaction_status.transaction_status import TransactionStatus


class StoreMoneyQuery(MoneyQuery):
    """Computes money-gap reads from cached ledger rows."""

    def __init__(
        self,
        *,
        transaction_store: TransactionStore,
        account_store: AccountStore,
    ) -> None:
        self._transaction_store = transaction_store
        self._account_store = account_store

    @override
    def month_summary(self, *, user_id: str, month: str) -> MonthSummary:
        rows = _month_rows(
            rows=self._transaction_store.list_all_for_user(user_id=user_id),
            month=month,
        )
        posted = [row for row in rows if row.status is TransactionStatus.posted]
        income_cents = sum(
            row.amount_cents
            for row in posted
            if row.direction is Direction.credit and row.category is Category.income
        )
        spend_by_category = _spend_by_category(posted)
        spend_cents = sum(row.spend_cents for row in spend_by_category)
        return MonthSummary(
            user_id=user_id,
            month=month,
            income_cents=income_cents,
            spend_cents=spend_cents,
            spend_by_category=spend_by_category,
            pending_count=sum(
                1 for row in rows if row.status is TransactionStatus.pending
            ),
            uncategorized_count=sum(1 for row in rows if row.category is None),
            unknown_purpose_count=sum(
                1
                for row in rows
                if row.business_purpose is BusinessPurpose.unknown
            ),
        )

    @override
    def account_months(self, *, user_id: str, month: str) -> list[AccountMonth]:
        rows = _month_rows(
            rows=self._transaction_store.list_all_for_user(user_id=user_id),
            month=month,
        )
        accounts = self._account_store.list_accounts(user_id=user_id)
        result: list[AccountMonth] = []
        for account in accounts:
            account_rows = [row for row in rows if row.account_id == account.account_id]
            posted = [
                row
                for row in account_rows
                if row.status is TransactionStatus.posted
            ]
            result.append(
                AccountMonth(
                    account_id=account.account_id,
                    kind=account.kind,
                    posted_in_cents=sum(
                        row.amount_cents
                        for row in posted
                        if row.direction is Direction.credit
                    ),
                    posted_out_cents=sum(
                        row.amount_cents
                        for row in posted
                        if row.direction is Direction.debit
                    ),
                    pending_out_cents=sum(
                        row.amount_cents
                        for row in account_rows
                        if row.status is TransactionStatus.pending
                        and row.direction is Direction.debit
                    ),
                )
            )
        return result

    @override
    def repeats(self, *, user_id: str) -> list[RepeatSeries]:
        rows = self._transaction_store.list_all_for_user(user_id=user_id)
        return _detect_repeats(rows)

    @override
    def safe_to_spend(self, *, user_id: str, month: str) -> SafeToSpend:
        summary = self.month_summary(user_id=user_id, month=month)
        rows = _month_rows(
            rows=self._transaction_store.list_all_for_user(user_id=user_id),
            month=month,
        )
        pending_out_cents = sum(
            row.amount_cents
            for row in rows
            if row.status is TransactionStatus.pending
            and row.direction is Direction.debit
        )
        posted_debit_ids = {
            row.transaction_id
            for row in rows
            if row.status is TransactionStatus.posted
            and row.direction is Direction.debit
        }
        repeat_cents = sum(
            series.amount_cents
            for series in self.repeats(user_id=user_id)
            if not any(
                transaction_id in posted_debit_ids
                for transaction_id in series.transaction_ids
            )
        )
        meals_half_hint_cents = 0
        for row in rows:
            if (
                row.status is TransactionStatus.posted
                and row.direction is Direction.debit
                and row.category is Category.meals
                and row.business_purpose is BusinessPurpose.business
            ):
                meals_half_hint_cents += row.amount_cents // 2
        caveats = [
            "Ledgerly does not provide account balances, so this number is cash flow, not cash on hand.",
            "Pending charges can still change or disappear.",
            "Repeating bills reduce what is safe to spend even when they are deductible.",
            "Business meals keep a 50% deductible hint; the rest stays personal.",
            "Tax reserve percent is unset; treat income as not fully spendable.",
        ]
        safe_to_spend_cents = (
            summary.income_cents
            - summary.spend_cents
            - pending_out_cents
            - repeat_cents
        )
        return SafeToSpend(
            user_id=user_id,
            month=month,
            income_cents=summary.income_cents,
            spend_cents=summary.spend_cents,
            pending_out_cents=pending_out_cents,
            repeat_cents=repeat_cents,
            meals_half_hint_cents=meals_half_hint_cents,
            safe_to_spend_cents=safe_to_spend_cents,
            caveats=caveats,
        )

    @override
    def link_detected_fields(self, *, user_id: str) -> None:
        rows = self._transaction_store.list_all_for_user(user_id=user_id)
        for credit, debit in _detect_refunds(rows):
            if credit.refund_of_id is None:
                self._transaction_store.set_refund_of_id(
                    user_id=user_id,
                    transaction_id=credit.transaction_id,
                    refund_of_id=debit.transaction_id,
                )
        for series in _detect_repeats(rows):
            for transaction_id in series.transaction_ids:
                current = self._transaction_store.get_transaction(
                    user_id=user_id,
                    transaction_id=transaction_id,
                )
                if current is not None and current.recurring_series_id is None:
                    self._transaction_store.set_recurring_series_id(
                        user_id=user_id,
                        transaction_id=transaction_id,
                        recurring_series_id=series.recurring_series_id,
                    )


def provide_store_money_query(
    *,
    transaction_store: TransactionStore,
    account_store: AccountStore,
) -> MoneyQuery:
    """A money query on the process ledger stores."""
    return StoreMoneyQuery(
        transaction_store=transaction_store,
        account_store=account_store,
    )


def _month_rows(
    *,
    rows: list[LedgerTransaction],
    month: str,
) -> list[LedgerTransaction]:
    start, end = parse_month(month)
    return [row for row in rows if start <= row.posted_on <= end]


def _spend_by_category(posted: list[LedgerTransaction]) -> list[CategorySpend]:
    totals: dict[str, int] = {}
    meals_business_cents = 0
    for row in posted:
        if row.category is Category.income:
            continue
        signed = (
            row.amount_cents
            if row.direction is Direction.debit
            else -row.amount_cents
        )
        category_key = (
            "uncategorized" if row.category is None else row.category.value
        )
        totals[category_key] = totals.get(category_key, 0) + signed
        if (
            row.category is Category.meals
            and row.direction is Direction.debit
            and row.business_purpose is BusinessPurpose.business
        ):
            meals_business_cents += row.amount_cents
    result: list[CategorySpend] = []
    for category, spend_cents in sorted(totals.items()):
        hint = None
        if category == Category.meals.value and meals_business_cents:
            hint = meals_business_cents // 2
        result.append(
            CategorySpend(
                category=category,
                spend_cents=spend_cents,
                deductible_hint_cents=hint,
            )
        )
    return result


def _detect_refunds(
    rows: list[LedgerTransaction],
) -> list[tuple[LedgerTransaction, LedgerTransaction]]:
    posted = [row for row in rows if row.status is TransactionStatus.posted]
    debits = [row for row in posted if row.direction is Direction.debit]
    credits = [
        row
        for row in posted
        if row.direction is Direction.credit and row.category is not Category.income
    ]
    used_debit_ids: set[str] = set()
    pairs: list[tuple[LedgerTransaction, LedgerTransaction]] = []
    for credit in credits:
        match = None
        for debit in debits:
            if debit.transaction_id in used_debit_ids:
                continue
            if (
                debit.account_id == credit.account_id
                and debit.merchant == credit.merchant
                and debit.amount_cents == credit.amount_cents
            ):
                match = debit
                break
        if match is not None:
            used_debit_ids.add(match.transaction_id)
            pairs.append((credit, match))
    return pairs


def _detect_repeats(rows: list[LedgerTransaction]) -> list[RepeatSeries]:
    groups: dict[tuple[str, str, int], list[LedgerTransaction]] = {}
    for row in rows:
        if row.direction is not Direction.debit:
            continue
        if row.status is not TransactionStatus.posted:
            continue
        key = (row.account_id, row.merchant, row.amount_cents)
        groups.setdefault(key, []).append(row)
    series_list: list[RepeatSeries] = []
    for (account_id, merchant, amount_cents), group in groups.items():
        looks_monthly = any(
            "month" in row.description.lower() for row in group
        )
        if len(group) < 2 and not looks_monthly:
            continue
        series_id = f"series_{account_id}_{merchant}_{amount_cents}".replace(" ", "_")
        series_list.append(
            RepeatSeries(
                recurring_series_id=series_id,
                account_id=account_id,
                merchant=merchant,
                amount_cents=amount_cents,
                transaction_ids=[row.transaction_id for row in group],
                cadence="monthly",
            )
        )
    return series_list
