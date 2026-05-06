from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from typing import Any

from strawpoll_api.api import make_handler
from strawpoll_api.store import PollStore


class APITests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = PollStore(":memory:")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.store),
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        host, port = self.server.server_address
        self.base_url = f"http://{host}:{port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.store.close()

    def test_create_vote_and_fetch_results(self) -> None:
        created = self.request(
            "POST",
            "/polls",
            {"question": "Ship this capstone?", "options": ["Yes", "Also yes"]},
        )
        option_id = created["options"][0]["id"]

        voted = self.request("POST", f"/polls/{created['id']}/vote", {"option_id": option_id})
        results = self.request("GET", f"/polls/{created['id']}/results")

        self.assertEqual("Ship this capstone?", created["question"])
        self.assertEqual([1, 0], [option["votes"] for option in voted["options"]])
        self.assertEqual([1, 0], [option["votes"] for option in results["options"]])

    def test_invalid_poll_payload_returns_bad_request(self) -> None:
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.request("POST", "/polls", {"question": "", "options": ["Only one"]})

        self.assertEqual(400, error.exception.code)

    def request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data,
            method=method,
            headers=headers,
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
