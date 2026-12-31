"""Django implementation of the transaction store."""

from datetime import date, datetime, timezone
from typing import override

from models.business_purpose.business_purpose import BusinessPurpose, parse_business_purpose
from models.category.category import Category, parse_category
from models.category_filter.category_filter import CategoryFilterOptions
from ledger_api.clients.ledger_db.protocol import LedgerDb
from models.direction.direction import parse_direction
from models.ledger_transaction.ledger_transaction import LedgerTransaction
from ledger_api.stores.transaction_store.protocol import TransactionStore
from models.transaction_cursor.transaction_cursor import (
    decode_transaction_cursor,
    encode_transaction_cursor,
)
from models.transaction_page.transaction_page import (
    DEFAULT_PAGE_LIMIT,
    MAX_PAGE_LIMIT,
    TransactionPage,
)
from models.transaction_status.transaction_status import (
    TransactionStatus,
    parse_transaction_status,
)


class DjangoTransactionStore(TransactionStore):
    """Persists ledger transactions in Postgres through Django."""

    def __init__(
        self,
        *,
        ledger_db: LedgerDb,
    ) -> None:
        self._ledger_db = ledger_db

    @override
    def upsert_from_ledgerly(
        self,
        *,
        user_id: str,
        row: LedgerTransaction,
    ) -> None:
        from ledger_api.ledger.models import LedgerTransactionRow

        existing = LedgerTransactionRow.objects.filter(
            transaction_id=row.transaction_id
        ).first()
        business_purpose = (
            existing.business_purpose
            if existing is not None
            else row.business_purpose.value
        )
        refund_of_id = existing.refund_of_id if existing is not None else row.refund_of_id
        recurring_series_id = (
            existing.recurring_series_id
            if existing is not None
            else row.recurring_series_id
        )
        LedgerTransactionRow.objects.update_or_create(
            transaction_id=row.transaction_id,
            defaults={
                "user_id": user_id,
                "account_id": row.account_id,
                "posted_on": row.posted_on,
                "amount_cents": row.amount_cents,
                "direction": row.direction.value,
                "currency": row.currency,
                "merchant": row.merchant,
                "category": None if row.category is None else row.category.value,
                "description": row.description,
                "status": row.status.value,
                "updated_at": row.updated_at,
                "business_purpose": business_purpose,
                "refund_of_id": refund_of_id,
                "recurring_series_id": recurring_series_id,
                "synced_at": row.synced_at,
            },
        )

    @override
    def get_transaction(
        self,
        *,
        user_id: str,
        transaction_id: str,
    ) -> LedgerTransaction | None:
        from ledger_api.ledger.models import LedgerTransactionRow

        found = LedgerTransactionRow.objects.filter(
            user_id=user_id,
            transaction_id=transaction_id,
        ).first()
        if found is None:
            return None
        return _to_model(found)

    @override
    def list_transactions(
        self,
        *,
        user_id: str,
        limit: int,
        cursor: str | None,
        categories: list[Category],
        include_uncategorized: bool,
        posted_from: date | None,
        posted_to: date | None,
        account_id: str | None,
        status: TransactionStatus | None,
    ) -> TransactionPage:
        from django.db.models import Q
        from ledger_api.ledger.models import LedgerTransactionRow

        page_limit = _clamp_limit(limit)
        query = LedgerTransactionRow.objects.filter(user_id=user_id)
        if categories or include_uncategorized:
            category_query = Q()
            if categories:
                category_query |= Q(
                    category__in=[item.value for item in categories]
                )
            if include_uncategorized:
                category_query |= Q(category__isnull=True)
            query = query.filter(category_query)
        if posted_from is not None:
            query = query.filter(posted_on__gte=posted_from)
        if posted_to is not None:
            query = query.filter(posted_on__lte=posted_to)
        if account_id is not None:
            query = query.filter(account_id=account_id)
        if status is not None:
            query = query.filter(status=status.value)
        if cursor is not None:
            cursor_posted_on, cursor_id = decode_transaction_cursor(cursor)
            query = query.filter(
                Q(posted_on__lt=cursor_posted_on)
                | Q(posted_on=cursor_posted_on, transaction_id__lt=cursor_id)
            )
        rows = list(
            query.order_by("-posted_on", "-transaction_id")[: page_limit + 1]
        )
        page_rows = rows[:page_limit]
        next_cursor = None
        if len(rows) > page_limit:
            last = page_rows[-1]
            next_cursor = encode_transaction_cursor(
                posted_on=last.posted_on,
                transaction_id=last.transaction_id,
            )
        return TransactionPage(
            transactions=[_to_model(row) for row in page_rows],
            next_cursor=next_cursor,
        )

    @override
    def list_categories(
        self,
        *,
        user_id: str,
    ) -> CategoryFilterOptions:
        from ledger_api.ledger.models import LedgerTransactionRow

        rows = LedgerTransactionRow.objects.filter(user_id=user_id)
        categories = sorted(
            {
                category
                for category in rows.exclude(category__isnull=True).values_list(
                    "category",
                    flat=True,
                )
                if category
            }
        )
        has_uncategorized = rows.filter(category__isnull=True).exists()
        return CategoryFilterOptions(
            categories=categories,
            has_uncategorized=has_uncategorized,
        )

    @override
    def list_all_for_user(
        self,
        *,
        user_id: str,
    ) -> list[LedgerTransaction]:
        from ledger_api.ledger.models import LedgerTransactionRow

        rows = LedgerTransactionRow.objects.filter(user_id=user_id).order_by(
            "-posted_on",
            "-transaction_id",
        )
        return [_to_model(row) for row in rows]

    @override
    def set_business_purpose(
        self,
        *,
        user_id: str,
        transaction_id: str,
        business_purpose: BusinessPurpose,
    ) -> LedgerTransaction | None:
        from ledger_api.ledger.models import LedgerTransactionRow

        updated = LedgerTransactionRow.objects.filter(
            user_id=user_id,
            transaction_id=transaction_id,
        ).update(business_purpose=business_purpose.value)
        if updated == 0:
            return None
        return self.get_transaction(user_id=user_id, transaction_id=transaction_id)

    @override
    def set_refund_of_id(
        self,
        *,
        user_id: str,
        transaction_id: str,
        refund_of_id: str,
    ) -> LedgerTransaction | None:
        from ledger_api.ledger.models import LedgerTransactionRow

        updated = LedgerTransactionRow.objects.filter(
            user_id=user_id,
            transaction_id=transaction_id,
        ).update(refund_of_id=refund_of_id)
        if updated == 0:
            return None
        return self.get_transaction(user_id=user_id, transaction_id=transaction_id)

    @override
    def set_recurring_series_id(
        self,
        *,
        user_id: str,
        transaction_id: str,
        recurring_series_id: str | None,
    ) -> LedgerTransaction | None:
        from ledger_api.ledger.models import LedgerTransactionRow

        updated = LedgerTransactionRow.objects.filter(
            user_id=user_id,
            transaction_id=transaction_id,
        ).update(recurring_series_id=recurring_series_id)
        if updated == 0:
            return None
        return self.get_transaction(user_id=user_id, transaction_id=transaction_id)


def provide_django_transaction_store(
    *,
    ledger_db: LedgerDb,
) -> TransactionStore:
    """A transaction store on the process ledger database."""
    return DjangoTransactionStore(ledger_db=ledger_db)


def _clamp_limit(limit: int) -> int:
    if limit < 1:
        return DEFAULT_PAGE_LIMIT
    if limit > MAX_PAGE_LIMIT:
        return MAX_PAGE_LIMIT
    return limit


def _to_model(row: object) -> LedgerTransaction:
    updated_at = row.updated_at
    synced_at = row.synced_at
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)
    if synced_at.tzinfo is None:
        synced_at = synced_at.replace(tzinfo=timezone.utc)
    return LedgerTransaction(
        transaction_id=row.transaction_id,
        user_id=row.user_id,
        account_id=row.account_id,
        posted_on=row.posted_on,
        amount_cents=row.amount_cents,
        direction=parse_direction(row.direction),
        currency=row.currency,
        merchant=row.merchant,
        category=parse_category(row.category),
        description=row.description,
        status=parse_transaction_status(row.status),
        updated_at=updated_at,
        business_purpose=parse_business_purpose(row.business_purpose),
        refund_of_id=row.refund_of_id,
        recurring_series_id=row.recurring_series_id,
        synced_at=synced_at,
    )
