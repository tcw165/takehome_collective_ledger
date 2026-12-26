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
