class Future:
    def __init__(self, loop):
        self.done = False
        self.result = None
        self.waiters = []
        self.loop = loop

    def __await__(self):
        if not self.done:
            yield self
        return self.result

    def set_result(self, value):
        if self.done:
            raise RuntimeError
        self.result = value
        self.done = True

        for task in self.waiters:
            task.waiting = False
            self.loop.ready.append(task)

        
        self.waiters.clear()