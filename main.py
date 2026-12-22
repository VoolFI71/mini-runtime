from collections import deque

class Pause:
    def __await__(self):
        res = yield "paused"
        return res

class EventLoop:
    def __init__(self):
        self.ready = deque()

    def create_task(self, coro):
        self.ready.append(coro)

    def run(self):
        while self.ready:
            coro = self.ready.popleft()
            try:
                coro.send(None)
                self.ready.append(coro)
            except StopIteration:
                pass

async def worker(name):
    for i in range(1, 4):
        print(i, name)
        await Pause()

eventloop = EventLoop()

eventloop.create_task(worker("A"))
eventloop.create_task(worker("B"))
eventloop.run()