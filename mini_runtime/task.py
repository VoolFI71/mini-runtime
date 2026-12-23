from .future import Future
from .events import get_running_loop

class Task(Future):

    def __init__(self, coro, loop):
        super().__init__(loop)
        self.coro = coro
        self.waiting = False

    def step(self):
        if not self.done and not self.waiting:
            try:
                val = self.coro.send(None)
                if isinstance(val, Future):
                    val.waiters.append(self)
                    self.waiting = True
            except StopIteration as error:
                self.set_result(error.value)
            except Exception as error:
                self.set_exception(error)


def create_task(coro):
    return get_running_loop().create_task(coro)
