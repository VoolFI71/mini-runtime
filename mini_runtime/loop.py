import heapq
import itertools
import selectors
import time
from collections import deque

from .events import _get_running_loop, _set_running_loop
from .future import Future
from .network import SocketMixin
from .task import Task


class Pause:
    def __await__(self):
        res = yield "paused"
        return res


class EventLoop(SocketMixin):
    def __init__(self):
        self.ready = deque()
        self.selector = selectors.DefaultSelector()
        self.current_task = None
        self.timers = []
        self.counter = itertools.count()

    def create_future(self):
        return Future(self)

    def create_task(self, coro):
        task = Task(coro, self)
        self.ready.append(task)
        return task

    def call_later(self, delay, future):
        launch_time = time.monotonic() + delay
        number = next(self.counter)
        heapq.heappush(self.timers, (launch_time, number, future))

    def _process_timers(self):
        time_now = time.monotonic()
        while self.timers and self.timers[0][0] <= time_now:
            _, _, future = heapq.heappop(self.timers)
            if not future.done:
                future.set_result(None)

    def _get_timeout(self):
        if self.ready:
            return 0
        if self.timers:
            return max(self.timers[0][0] - time.monotonic(), 0)
        return None

    def run(self):
        if _get_running_loop() is not None:
            raise RuntimeError("An event loop is already running in this thread")

        _set_running_loop(self)
        try:
            while self.ready or self.selector.get_map() or self.timers:
                if self.selector.get_map():
                    events = self.selector.select(self._get_timeout())
                    for key, _ in events:
                        self.selector.unregister(key.fileobj)
                        task = key.data
                        task.waiting = False
                        self.ready.append(task)
                elif not self.ready:
                    time.sleep(self._get_timeout())
                self._process_timers()
                for _ in range(min(16, len(self.ready))):
                    task = self.ready.popleft()
                    self.current_task = task
                    try:
                        task.step()
                    finally:
                        self.current_task = None

                    if not task.done and not task.waiting:
                        self.ready.append(task)
        finally:
            _set_running_loop(None)
