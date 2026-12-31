"""API views. Each request reads services from the process container."""

from datetime import date, datetime, timezone

from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response

from models.business_purpose.business_purpose import parse_business_purpose
from models.category.category import parse_category
from models.category_filter.category_filter import parse_category_filters
from ledger_api.di.deps import get_app_container
from models.ledger_transaction.ledger_transaction import parse_ledgerly_transaction
from models.month_summary.month_summary import parse_month
from models.transaction_page.transaction_page import (
    DEFAULT_PAGE_LIMIT,
    PAGE_SIZE_OPTIONS,
)
from models.transaction_status.transaction_status import parse_transaction_status


@api_view(["GET"])
def ping(request: Request) -> Response:
    del request
    container = get_app_container()
    ledger_db = container.ledger_db()
    ledgerly_client = container.ledgerly_client()
    ledger_db.ping()
    vendor = ledgerly_client.health()
    return Response({"db": "ok", "vendor": vendor["status"]})


@api_view(["GET"])
def transactions(request: Request) -> Response:
    container = get_app_container()
    user_store = container.user_store()
    transaction_store = container.transaction_store()
    user = user_store.get_seeded_user()
    try:
        limit = _parse_limit(request.query_params.get("limit"))
        categories, include_uncategorized = parse_category_filters(
            request.query_params.getlist("category")
        )
        posted_from = _parse_optional_date(request.query_params.get("posted_from"))
        posted_to = _parse_optional_date(request.query_params.get("posted_to"))
        status = _parse_optional_status(request.query_params.get("status"))
    except ValueError as error:
        return Response({"error": str(error)}, status=400)
    cursor = request.query_params.get("cursor")
    account_id = request.query_params.get("account_id")
    try:
        page = transaction_store.list_transactions(
            user_id=user.user_id,
            limit=limit,
            cursor=cursor,
            categories=categories,
            include_uncategorized=include_uncategorized,
            posted_from=posted_from,
            posted_to=posted_to,
            account_id=account_id,
            status=status,
        )
        category_options = transaction_store.list_categories(user_id=user.user_id)
    except ValueError as error:
        return Response({"error": str(error)}, status=400)
    return Response(
        {
            "user_id": user.user_id,
            "transactions": [row.to_api() for row in page.transactions],
            "next_cursor": page.next_cursor,
            "page_size_options": list(PAGE_SIZE_OPTIONS),
            "categories": category_options.chip_values(),
        }
    )


@api_view(["GET", "PATCH"])
def transaction_detail(request: Request, transaction_id: str) -> Response:
    container = get_app_container()
    user_store = container.user_store()
    transaction_store = container.transaction_store()
    ledgerly_client = container.ledgerly_client()
    user = user_store.get_seeded_user()
    if request.method == "GET":
        row = transaction_store.get_transaction(
            user_id=user.user_id,
            transaction_id=transaction_id,
        )
        if row is None:
            return Response({"error": "not found"}, status=404)
        return Response(row.to_api())
    has_category = "category" in request.data
    category_value = request.data.get("category", None)
    description = request.data.get("description", None)
    if not has_category and description is None:
        return Response({"error": "category or description is required"}, status=400)
    category_text = None
    clear_category = False
    if has_category:
        if category_value is None:
            clear_category = True
        elif not isinstance(category_value, str):
            return Response({"error": "category must be a string"}, status=400)
        else:
            try:
                parse_category(category_value)
            except ValueError:
                return Response({"error": "unknown category"}, status=400)
            category_text = category_value
    if description is not None and not isinstance(description, str):
        return Response({"error": "description must be a string"}, status=400)
    try:
        updated = ledgerly_client.update_transaction(
            transaction_id=transaction_id,
            category=category_text,
            description=description,
            clear_category=clear_category,
        )
    except RuntimeError as error:
        return Response({"error": str(error)}, status=502)
    row = parse_ledgerly_transaction(
        user_id=user.user_id,
        row=updated,
        synced_at=datetime.now(timezone.utc),
    )
    transaction_store.upsert_from_ledgerly(
        user_id=user.user_id,
        row=row,
    )
    stored = transaction_store.get_transaction(
        user_id=user.user_id,
        transaction_id=transaction_id,
    )
    if stored is None:
        return Response({"error": "not found"}, status=404)
    return Response(stored.to_api())


@api_view(["PATCH"])
def transaction_purpose(request: Request, transaction_id: str) -> Response:
    container = get_app_container()
    user_store = container.user_store()
    transaction_store = container.transaction_store()
    user = user_store.get_seeded_user()
    purpose_value = request.data.get("business_purpose")
    if not isinstance(purpose_value, str):
        return Response({"error": "business_purpose is required"}, status=400)
    try:
        purpose = parse_business_purpose(purpose_value)
    except ValueError:
        return Response({"error": "unknown business_purpose"}, status=400)
    stored = transaction_store.set_business_purpose(
        user_id=user.user_id,
        transaction_id=transaction_id,
        business_purpose=purpose,
    )
    if stored is None:
        return Response({"error": "not found"}, status=404)
    return Response(stored.to_api())


@api_view(["POST"])
def transaction_refund_of(request: Request, transaction_id: str) -> Response:
    container = get_app_container()
    user_store = container.user_store()
    transaction_store = container.transaction_store()
    user = user_store.get_seeded_user()
    refund_of_id = request.data.get("refund_of_id")
    if not isinstance(refund_of_id, str) or not refund_of_id:
        return Response({"error": "refund_of_id is required"}, status=400)
    original = transaction_store.get_transaction(
        user_id=user.user_id,
        transaction_id=refund_of_id,
    )
    if original is None:
        return Response({"error": "original transaction not found"}, status=404)
    stored = transaction_store.set_refund_of_id(
        user_id=user.user_id,
        transaction_id=transaction_id,
        refund_of_id=refund_of_id,
    )
    if stored is None:
        return Response({"error": "not found"}, status=404)
    return Response(stored.to_api())


@api_view(["GET"])
def summary(request: Request) -> Response:
    return _month_read(request, kind="summary")


@api_view(["GET"])
def accounts(request: Request) -> Response:
    container = get_app_container()
    user_store = container.user_store()
    money_query = container.money_query()
    user = user_store.get_seeded_user()
    month = request.query_params.get("month")
    if month is None:
        return Response({"error": "month is required"}, status=400)
    try:
        parse_month(month)
    except ValueError:
        return Response({"error": "month must be YYYY-MM"}, status=400)
    money_query.link_detected_fields(user_id=user.user_id)
    rows = money_query.account_months(user_id=user.user_id, month=month)
    return Response(
        {
            "user_id": user.user_id,
            "month": month,
            "accounts": [row.to_api() for row in rows],
        }
    )


@api_view(["GET"])
def repeats(request: Request) -> Response:
    del request
    container = get_app_container()
    user_store = container.user_store()
    money_query = container.money_query()
    user = user_store.get_seeded_user()
    money_query.link_detected_fields(user_id=user.user_id)
    series = money_query.repeats(user_id=user.user_id)
    return Response(
        {
            "user_id": user.user_id,
            "repeats": [row.to_api() for row in series],
        }
    )


@api_view(["GET"])
def safe_to_spend(request: Request) -> Response:
    return _month_read(request, kind="safe_to_spend")


def _month_read(request: Request, *, kind: str) -> Response:
    container = get_app_container()
    user_store = container.user_store()
    money_query = container.money_query()
    user = user_store.get_seeded_user()
    month = request.query_params.get("month")
    if month is None:
        return Response({"error": "month is required"}, status=400)
    try:
        parse_month(month)
    except ValueError:
        return Response({"error": "month must be YYYY-MM"}, status=400)
    money_query.link_detected_fields(user_id=user.user_id)
    if kind == "summary":
        body = money_query.month_summary(
            user_id=user.user_id,
            month=month,
        )
    else:
        body = money_query.safe_to_spend(
            user_id=user.user_id,
            month=month,
        )
    return Response(body.to_api())


def _parse_limit(value: str | None) -> int:
    if value is None or value == "":
        return DEFAULT_PAGE_LIMIT
    try:
        limit = int(value)
    except ValueError as error:
        raise ValueError("limit must be an integer") from error
    if limit not in PAGE_SIZE_OPTIONS:
        raise ValueError("limit must be 25, 50, 75, or 100")
    return limit


def _parse_optional_date(value: str | None) -> date | None:
    if value is None or value == "":
        return None
    return date.fromisoformat(value)


def _parse_optional_status(value: str | None):
    if value is None or value == "":
        return None
    return parse_transaction_status(value)
