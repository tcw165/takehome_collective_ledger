"""API views. Each request reads services from the process container."""

from rest_framework.decorators import api_view
from rest_framework.response import Response

from di.deps import get_app_container


@api_view(["GET"])
def ping(request):
    container = get_app_container()
    container.ledger_db().ping()
    vendor = container.ledgerly_client().health()
    return Response({"db": "ok", "vendor": vendor["status"]})


@api_view(["GET"])
def transactions(request):
    container = get_app_container()
    page = container.ledgerly_client().list_transactions(
        limit=50,
        cursor=None,
    )
    return Response({"results": page["data"]})


@api_view(["POST"])
def sync(request):
    del request
    container = get_app_container()
    user = container.user_store().get_seeded_user()
    synced_count = container.ledgerly_sync().sync_user(user_id=user.user_id)
    return Response({"user_id": user.user_id, "synced_count": synced_count})
