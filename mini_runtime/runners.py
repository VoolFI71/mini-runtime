from .events import _get_running_loop
from .loop import EventLoop


def run(coro):
    """Run a coroutine in a fresh loop until the loop is idle."""
    if _get_running_loop() is not None:
        raise RuntimeError("An event loop is already running in this thread")

    loop = EventLoop()
    try:
        task = loop.create_task(coro)
        loop.run()
        if not task.done:
            raise RuntimeError("Event loop stopped before the main task completed")
        if task.exception is not None:
            raise task.exception
        return task.result
    finally:
        loop.selector.close()
