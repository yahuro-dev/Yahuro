import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import satellite_bridge

HOST = "127.0.0.1"
PORT = 8766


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

    def do_POST(self):
        if self.path != "/command":
            self.reply(404, {"error": "Not found"})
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

    print("[Satellite IPC] Online", flush=True)
    return server
