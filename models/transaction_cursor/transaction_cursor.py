"""Opaque keyset cursor for transaction list pagination."""

import base64
from datetime import date


def encode_transaction_cursor(*, posted_on: date, transaction_id: str) -> str:
    """Encode the last row of a page as an opaque cursor."""
    raw = f"{posted_on.isoformat()}|{transaction_id}".encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii")


def decode_transaction_cursor(cursor: str) -> tuple[date, str]:
    """Decode a cursor into ``(posted_on, transaction_id)``.

    Raises ValueError when the cursor is malformed.
    """
    try:
        raw = base64.urlsafe_b64decode(cursor.encode("ascii")).decode("utf-8")
    except (ValueError, UnicodeDecodeError) as error:
        raise ValueError("invalid transaction cursor") from error
    posted_on_text, separator, transaction_id = raw.partition("|")
    if separator != "|" or not transaction_id:
        raise ValueError("invalid transaction cursor")
    return date.fromisoformat(posted_on_text), transaction_id
