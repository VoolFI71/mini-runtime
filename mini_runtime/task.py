from .events import get_running_loop
from .future import Future
from .network import IOWait


class Task(Future):

    def __init__(self, coro, loop):
        super().__init__(loop)
        self.coro = coro
        self.waiting = False

    def step(self):
        if not self.done and not self.waiting:
            try:
                request = self.coro.send(None)
                while isinstance(request, IOWait):
                    try:
                        self.loop.selector.register(request.sock, request.event, self)
                    except (KeyError, ValueError, OSError) as error:
                        # Let the coroutine handle registration failures at the await site.
                        request = self.coro.throw(error)
                    else:
                        self.waiting = True
                        return
                if isinstance(request, Future):
                    request.waiters.append(self)
                    self.waiting = True
            except StopIteration as error:
                self.set_result(error.value)
            except Exception as error:
                self.set_exception(error)


def create_task(coro):
    return get_running_loop().create_task(coro)


def current_task():
    return get_running_loop().current_task
