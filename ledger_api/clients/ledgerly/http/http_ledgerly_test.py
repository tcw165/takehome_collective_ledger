import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from ledger_api.clients.ledgerly.http.http_ledgerly import HttpLedgerly, provide_http_ledgerly
from ledger_api.clients.ledgerly.protocol import LedgerlyClient


_ROWS = {
    "txn_000001": {
        "id": "txn_000001",
        "category": "meals",
        "description": "Client coffee",
    }
}


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        del format, args

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._send(200, {"status": "ok"})
            return
        if parsed.path == "/v1/transactions":
            query = parse_qs(parsed.query)
            limit = query.get("limit", ["50"])[0]
            self._send(
                200,
                {
                    "data": list(_ROWS.values())[: int(limit)],
                    "next_cursor": None,
                    "limit": limit,
                    "cursor": query.get("cursor", [None])[0],
                },
            )
            return
        if parsed.path == "/v1/transactions/txn_000001":
            self._send(200, _ROWS["txn_000001"])
            return
        self._send(404, {"error": {"code": "not_found"}})

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/v1/transactions/txn_000001":
            self._send(404, {"error": {"code": "not_found"}})
            return
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        row = dict(_ROWS["txn_000001"])
        row.update(body)
        self._send(200, row)

    def _send(self, status: int, body: dict[str, object]) -> None:
        payload = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class HttpLedgerlyTest(unittest.TestCase):
    def setUp(self) -> None:
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._thread = threading.Thread(
            target=self._server.serve_forever,
            daemon=True,
        )
        self._thread.start()
        host, port = self._server.server_address[:2]
        self._client = HttpLedgerly(vendor_url=f"http://{host}:{port}")

    def tearDown(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=2)

    def test_http_client_matches_protocol(self) -> None:
        self.assertIsInstance(self._client, LedgerlyClient)
        self.assertIsInstance(
            provide_http_ledgerly(vendor_url="http://vendor:8080"),
            LedgerlyClient,
        )

    def test_health_returns_vendor_status(self) -> None:
        self.assertEqual(self._client.health(), {"status": "ok"})

    def test_list_transactions_sends_limit_and_cursor(self) -> None:
        page = self._client.list_transactions(
            limit=1,
            cursor="abc",
        )
        self.assertEqual(page["limit"], "1")
        self.assertEqual(page["cursor"], "abc")
        self.assertEqual(len(page["data"]), 1)

    def test_unavailable_vendor_raises_runtime_error(self) -> None:
        client = HttpLedgerly(vendor_url="http://127.0.0.1:1", timeout_seconds=0.2)
        with self.assertRaises(RuntimeError) as raised:
            client.health()
        self.assertIn("unavailable", str(raised.exception))

    def test_get_and_update_transaction(self) -> None:
        row = self._client.get_transaction(transaction_id="txn_000001")
        self.assertEqual(row["id"], "txn_000001")
        updated = self._client.update_transaction(
            transaction_id="txn_000001",
            category="travel",
            description=None,
            clear_category=False,
        )
        self.assertEqual(updated["category"], "travel")
        self.assertEqual(updated["description"], "Client coffee")
        cleared = self._client.update_transaction(
            transaction_id="txn_000001",
            category=None,
            description=None,
            clear_category=True,
        )
        self.assertIsNone(cleared["category"])


if __name__ == "__main__":
    unittest.main()
