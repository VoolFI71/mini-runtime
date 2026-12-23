class Future:
    def __init__(self, loop):
        self.done = False
        self.result = None
        self.waiters = []
        self.loop = loop
        self.exception = None


    def __await__(self):
        if not self.done:
            yield self
        if self.exception is not None:
            raise self.exception
        return self.result

    def _wake_waiters(self):
        for task in self.waiters:
            task.waiting = False
            self.loop.ready.append(task)
        self.waiters.clear()

    def set_result(self, value):
        if self.done:
            raise RuntimeError

        self.result = value
        self.done = True

        self._wake_waiters()

    def set_exception(self, exception):
        if self.done:
            raise RuntimeError

        self.exception = exception
        self.done = True

        self._wake_waiters()
