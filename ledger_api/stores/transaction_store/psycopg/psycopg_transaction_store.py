"""Psycopg implementation of the transaction store."""

from datetime import date, datetime, timezone
from typing import override

from ledger_api.stores.transaction_store.protocol import TransactionStore
from models.business_purpose.business_purpose import BusinessPurpose, parse_business_purpose
from models.category.category import Category, parse_category
from models.category_filter.category_filter import CategoryFilterOptions
from models.direction.direction import parse_direction
from models.ledger_transaction.ledger_transaction import LedgerTransaction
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

_SELECT_COLUMNS = """
    transaction_id,
    user_id,
    account_id,
    posted_on,
    amount_cents,
    direction,
    currency,
    merchant,
    category,
    description,
    status,
    updated_at,
    business_purpose,
    refund_of_id,
    recurring_series_id,
    synced_at
"""


class PsycopgTransactionStore(TransactionStore):
    """Persists ledger transactions in Postgres through psycopg."""

    def __init__(
        self,
        *,
        db_connection: object,
    ) -> None:
        self._connection = db_connection

    @override
    def upsert_from_ledgerly(
        self,
        *,
        user_id: str,
        row: LedgerTransaction,
    ) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO ledger_transaction (
                    transaction_id,
                    user_id,
                    account_id,
                    posted_on,
                    amount_cents,
                    direction,
                    currency,
                    merchant,
                    category,
                    description,
                    status,
                    updated_at,
                    business_purpose,
                    refund_of_id,
                    recurring_series_id,
                    synced_at
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (transaction_id) DO UPDATE SET
                    user_id = EXCLUDED.user_id,
                    account_id = EXCLUDED.account_id,
                    posted_on = EXCLUDED.posted_on,
                    amount_cents = EXCLUDED.amount_cents,
                    direction = EXCLUDED.direction,
                    currency = EXCLUDED.currency,
                    merchant = EXCLUDED.merchant,
                    category = EXCLUDED.category,
                    description = EXCLUDED.description,
                    status = EXCLUDED.status,
                    updated_at = EXCLUDED.updated_at,
                    synced_at = EXCLUDED.synced_at
                """,
                (
                    row.transaction_id,
                    user_id,
                    row.account_id,
                    row.posted_on,
                    row.amount_cents,
                    row.direction.value,
                    row.currency,
                    row.merchant,
                    None if row.category is None else row.category.value,
                    row.description,
                    row.status.value,
                    row.updated_at,
                    row.business_purpose.value,
                    row.refund_of_id,
                    row.recurring_series_id,
                    row.synced_at,
                ),
            )
        self._connection.commit()

    @override
    def get_transaction(
        self,
        *,
        user_id: str,
        transaction_id: str,
    ) -> LedgerTransaction | None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT {_SELECT_COLUMNS}
                FROM ledger_transaction
                WHERE user_id = %s AND transaction_id = %s
                """,
                (user_id, transaction_id),
            )
            found = cursor.fetchone()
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
        page_limit = _clamp_limit(limit)
        clauses = ["user_id = %s"]
        params: list[object] = [user_id]
        if categories or include_uncategorized:
            category_clauses: list[str] = []
            if categories:
                placeholders = ", ".join(["%s"] * len(categories))
                category_clauses.append(f"category IN ({placeholders})")
                params.extend(item.value for item in categories)
            if include_uncategorized:
                category_clauses.append("category IS NULL")
            clauses.append("(" + " OR ".join(category_clauses) + ")")
        if posted_from is not None:
            clauses.append("posted_on >= %s")
            params.append(posted_from)
        if posted_to is not None:
            clauses.append("posted_on <= %s")
            params.append(posted_to)
        if account_id is not None:
            clauses.append("account_id = %s")
            params.append(account_id)
        if status is not None:
            clauses.append("status = %s")
            params.append(status.value)
        if cursor is not None:
            cursor_posted_on, cursor_id = decode_transaction_cursor(cursor)
            clauses.append(
                "(posted_on < %s OR (posted_on = %s AND transaction_id < %s))"
            )
            params.extend([cursor_posted_on, cursor_posted_on, cursor_id])
        params.append(page_limit + 1)
        with self._connection.cursor() as db_cursor:
            db_cursor.execute(
                f"""
                SELECT {_SELECT_COLUMNS}
                FROM ledger_transaction
                WHERE {" AND ".join(clauses)}
                ORDER BY posted_on DESC, transaction_id DESC
                LIMIT %s
                """,
                tuple(params),
            )
            rows = db_cursor.fetchall()
        page_rows = rows[:page_limit]
        next_cursor = None
        if len(rows) > page_limit:
            last = page_rows[-1]
            next_cursor = encode_transaction_cursor(
                posted_on=last[3],
                transaction_id=str(last[0]),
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
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT DISTINCT category
                FROM ledger_transaction
                WHERE user_id = %s AND category IS NOT NULL
                ORDER BY category
                """,
                (user_id,),
            )
            categories = [str(row[0]) for row in cursor.fetchall()]
            cursor.execute(
                """
                SELECT 1
                FROM ledger_transaction
                WHERE user_id = %s AND category IS NULL
                LIMIT 1
                """,
                (user_id,),
            )
            has_uncategorized = cursor.fetchone() is not None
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
        with self._connection.cursor() as cursor:
            cursor.execute(
                f"""
                SELECT {_SELECT_COLUMNS}
                FROM ledger_transaction
                WHERE user_id = %s
                ORDER BY posted_on DESC, transaction_id DESC
                """,
                (user_id,),
            )
            rows = cursor.fetchall()
        return [_to_model(row) for row in rows]

    @override
    def set_business_purpose(
        self,
        *,
        user_id: str,
        transaction_id: str,
        business_purpose: BusinessPurpose,
    ) -> LedgerTransaction | None:
        return self._update_field(
            user_id=user_id,
            transaction_id=transaction_id,
            column="business_purpose",
            value=business_purpose.value,
        )

    @override
    def set_refund_of_id(
        self,
        *,
        user_id: str,
        transaction_id: str,
        refund_of_id: str,
    ) -> LedgerTransaction | None:
        return self._update_field(
            user_id=user_id,
            transaction_id=transaction_id,
            column="refund_of_id",
            value=refund_of_id,
        )

    @override
    def set_recurring_series_id(
        self,
        *,
        user_id: str,
        transaction_id: str,
        recurring_series_id: str | None,
    ) -> LedgerTransaction | None:
        return self._update_field(
            user_id=user_id,
            transaction_id=transaction_id,
            column="recurring_series_id",
            value=recurring_series_id,
        )

    def _update_field(
        self,
        *,
        user_id: str,
        transaction_id: str,
        column: str,
        value: str | None,
    ) -> LedgerTransaction | None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                f"""
                UPDATE ledger_transaction
                SET {column} = %s
                WHERE user_id = %s AND transaction_id = %s
                """,
                (value, user_id, transaction_id),
            )
            updated = cursor.rowcount
        self._connection.commit()
        if updated == 0:
            return None
        return self.get_transaction(user_id=user_id, transaction_id=transaction_id)


def provide_psycopg_transaction_store(
    *,
    db_connection: object,
) -> TransactionStore:
    """A transaction store on a psycopg Postgres connection."""
    return PsycopgTransactionStore(db_connection=db_connection)


def _clamp_limit(limit: int) -> int:
    if limit < 1:
        return DEFAULT_PAGE_LIMIT
    if limit > MAX_PAGE_LIMIT:
        return MAX_PAGE_LIMIT
    return limit


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _to_model(row: tuple[object, ...]) -> LedgerTransaction:
    category = row[8]
    return LedgerTransaction(
        transaction_id=str(row[0]),
        user_id=str(row[1]),
        account_id=str(row[2]),
        posted_on=row[3],
        amount_cents=int(row[4]),
        direction=parse_direction(str(row[5])),
        currency=str(row[6]),
        merchant=str(row[7]),
        category=None if category is None else parse_category(str(category)),
        description=str(row[9]),
        status=parse_transaction_status(str(row[10])),
        updated_at=_aware(row[11]),
        business_purpose=parse_business_purpose(str(row[12])),
        refund_of_id=None if row[13] is None else str(row[13]),
        recurring_series_id=None if row[14] is None else str(row[14]),
        synced_at=_aware(row[15]),
    )
