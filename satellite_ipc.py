import hmac
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import satellite_bridge

HOST = "127.0.0.1"
PORT = 8766
# YH-009: /command requires this shared token (Authorization: Bearer <token>
# or X-Yahuro-Token header). Fail closed when it is not configured, so a
# random local process cannot drive Yahuro through the loopback endpoint.
TOKEN = os.environ.get("YAHURO_SATELLITE_TOKEN", "").strip()


class Handler(BaseHTTPRequestHandler):

    def reply(self, code, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self.reply(200, {"online": True})
        else:
            self.reply(404, {"error": "Not found"})

    def authorized(self):
        if not TOKEN:
            return False
        supplied = self.headers.get("X-Yahuro-Token", "")
        auth = self.headers.get("Authorization", "")
        if not supplied and auth.lower().startswith("bearer "):
            supplied = auth[7:].strip()
        return bool(supplied) and hmac.compare_digest(supplied, TOKEN)

    def do_POST(self):
        if self.path != "/command":
            self.reply(404, {"error": "Not found"})
            return

        if not TOKEN:
            self.reply(503, {"error": "Satellite token not configured"})
            return

        if not self.authorized():
            self.reply(401, {"error": "Unauthorized"})
            return

        try:
            length = int(self.headers.get("Content-Length", 0))

            if not 0 < length <= 4096:
                raise ValueError("Invalid request size")

            data = json.loads(self.rfile.read(length))
            command = data.get("command", "")

            if not isinstance(command, str):
                raise ValueError("Invalid command")

            command = command.strip()

            if not command or len(command) > 500:
                raise ValueError("Invalid command length")

            if command.startswith("__"):
                raise ValueError("Internal commands prohibited")

            request_id = satellite_bridge.submit(command)
            response = satellite_bridge.wait_response(request_id)

            self.reply(200, {
                "request_id": request_id,
                "response": response
            })

        except ValueError:
            self.reply(400, {"error": "Invalid request"})

        except TimeoutError:
            self.reply(504, {"error": "Response timed out"})

        except Exception:
            self.reply(503, {"error": "Yahuro unavailable"})


def start():
    server = ThreadingHTTPServer((HOST, PORT), Handler)

    threading.Thread(
        target=server.serve_forever,
        daemon=True
    ).start()

    if not TOKEN:
        print("[Satellite IPC] YAHURO_SATELLITE_TOKEN not set; "
              "/command disabled", flush=True)
    print("[Satellite IPC] Online", flush=True)
    return server
