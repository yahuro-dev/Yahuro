import queue
import threading
import uuid

requests = queue.Queue(maxsize=8)
pending = {}
cancelled = set()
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


def begin(request_id):
    """Called by the consumer after dequeue. False if cancelled/unknown."""
    with lock:
        if request_id in cancelled:
            cancelled.discard(request_id)
            return False
        return request_id in pending


def cancel(request_id):
    """Cancel a request: drop it from the queue if still queued and make
    sure a late completion is discarded instead of delivered."""
    with lock:
        pending.pop(request_id, None)
        cancelled.add(request_id)
        # Remove the queued tuple so a timed-out command never runs later.
        with requests.mutex:
            kept = [item for item in requests.queue if item[0] != request_id]
            if len(kept) != len(requests.queue):
                requests.queue.clear()
                requests.queue.extend(kept)
                requests.not_full.notify_all()
                # It will never be dequeued/completed, so no tombstone needed.
                cancelled.discard(request_id)


def complete(request_id, response):
    with lock:
        if request_id in cancelled:
            cancelled.discard(request_id)
            return False
        item = pending.get(request_id)
        if item:
            item["response"] = response
            item["event"].set()
            return True
        return False


def wait_response(request_id, timeout=90):
    with lock:
        item = pending.get(request_id)

    if item is None:
        raise RuntimeError("Unknown request")

    ready = item["event"].wait(timeout)

    if not ready:
        # YH-010: a timeout cancels the command instead of leaving it
        # queued to execute later with nobody waiting for the answer.
        cancel(request_id)
        raise TimeoutError("Yahuro response timed out")

    with lock:
        pending.pop(request_id, None)

    return item["response"]
