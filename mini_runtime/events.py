import threading

_running_loop = threading.local()


def _set_running_loop(loop):
    _running_loop.loop = loop


def _get_running_loop():
    return getattr(_running_loop, "loop", None)


def get_running_loop():
    """Return the active loop in this thread or raise RuntimeError."""
    loop = _get_running_loop()
    if loop is None:
        raise RuntimeError("no running event loop")
    return loop
