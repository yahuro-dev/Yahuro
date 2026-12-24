import queue
import threading
import uuid

requests = queue.Queue(maxsize=8)
pending = {}
lock = threading.Lock()


def submit(command):
    request_id = uuid.uuid4().hex
    event = threading.Event()

    with lock:
        pending[request_id] = {
            "event": event,
            "response": None
        }

    try:
        requests.put_nowait((request_id, command))
    except queue.Full:
        with lock:
            pending.pop(request_id, None)
        raise RuntimeError("Yahuro is busy")

    return request_id


def complete(request_id, response):
    with lock:
        item = pending.get(request_id)
        if item:
            item["response"] = response
            item["event"].set()


def wait_response(request_id, timeout=90):
    with lock:
        item = pending.get(request_id)

    if item is None:
        raise RuntimeError("Unknown request")

    ready = item["event"].wait(timeout)

    with lock:
        pending.pop(request_id, None)

    if not ready:
        raise TimeoutError("Yahuro response timed out")

    return item["response"]
