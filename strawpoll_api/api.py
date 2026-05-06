from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

from strawpoll_api.store import OptionNotFound, PollNotFound, PollStore, ValidationError


def make_handler(store: PollStore) -> type[BaseHTTPRequestHandler]:
    class PollAPIHandler(BaseHTTPRequestHandler):
        server_version = "StrawpollAPI/0.1"

        def do_GET(self) -> None:
            parts = self._path_parts()

            try:
                if parts == ["health"]:
                    self._send_json(HTTPStatus.OK, {"status": "ok"})
                    return

                if len(parts) == 2 and parts[0] == "polls":
                    self._send_json(HTTPStatus.OK, store.get_poll(parts[1]))
                    return

                if len(parts) == 3 and parts[0] == "polls" and parts[2] == "results":
                    self._send_json(HTTPStatus.OK, store.get_results(parts[1]))
                    return

                self._send_error(HTTPStatus.NOT_FOUND, "route not found")
            except PollNotFound as exc:
                self._send_error(HTTPStatus.NOT_FOUND, str(exc))

        def do_POST(self) -> None:
            parts = self._path_parts()

            try:
                if parts == ["polls"]:
                    payload = self._read_json()
                    poll = store.create_poll(
                        payload.get("question", ""),
                        payload.get("options", []),
                    )
                    self._send_json(HTTPStatus.CREATED, poll)
                    return

                if len(parts) == 3 and parts[0] == "polls" and parts[2] == "vote":
                    payload = self._read_json()
                    poll = store.vote(parts[1], payload.get("option_id", ""))
                    self._send_json(HTTPStatus.OK, poll)
                    return

                self._send_error(HTTPStatus.NOT_FOUND, "route not found")
            except ValidationError as exc:
                self._send_error(HTTPStatus.BAD_REQUEST, str(exc))
            except (PollNotFound, OptionNotFound) as exc:
                self._send_error(HTTPStatus.NOT_FOUND, str(exc))

        def log_message(self, format: str, *args: Any) -> None:
            return

        def _path_parts(self) -> list[str]:
            path = urlparse(self.path).path.strip("/")
            if not path:
                return []
            return path.split("/")

        def _read_json(self) -> dict[str, Any]:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length) if content_length else b"{}"

            try:
                payload = json.loads(raw_body.decode("utf-8"))
            except json.JSONDecodeError as exc:
                raise ValidationError("request body must be valid JSON.") from exc

            if not isinstance(payload, dict):
                raise ValidationError("request body must be a JSON object.")
            return payload

        def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, indent=2).encode("utf-8")
            self.send_response(status.value)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_error(self, status: HTTPStatus, message: str) -> None:
            self._send_json(status, {"error": message})

    return PollAPIHandler


def run_server(host: str, port: int, database_path: str) -> None:
    store = PollStore(database_path)
    server = ThreadingHTTPServer((host, port), make_handler(store))

    print(f"Serving Strawpoll API on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        store.close()
