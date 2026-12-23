from .future import Future


class Task:
    def __init__(self, coro):
        self.coro = coro
        self.done = False
        self.result = None
        self.waiting = False

    def step(self):
        if not self.done and not self.waiting:
            try:
                val = self.coro.send(None)
                if isinstance(val, Future):
                    val.waiters.append(self)
                    self.waiting = True
            except StopIteration as error:
                self.done = True
                self.result = error.value
