class Task:
    def __init__(self, coro):
        self.coro = coro
        self.done = False
        self.result = None
    def step(self):
        if not self.done:
            try:
                self.coro.send(None)
            except StopIteration as error:
                self.done = True
                self.result = error.value
