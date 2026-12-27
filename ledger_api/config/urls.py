from django.urls import path

from ledger_api.config import views

urlpatterns = [
    path("api/ping", views.ping),
    path("api/sync", views.sync),
    path("api/transactions", views.transactions),
    path("api/transactions/<str:transaction_id>", views.transaction_detail),
    path(
        "api/transactions/<str:transaction_id>/purpose",
        views.transaction_purpose,
    ),
    path(
        "api/transactions/<str:transaction_id>/refund-of",
        views.transaction_refund_of,
    ),
    path("api/summary", views.summary),
    path("api/accounts", views.accounts),
    path("api/repeats", views.repeats),
    path("api/safe-to-spend", views.safe_to_spend),
]
