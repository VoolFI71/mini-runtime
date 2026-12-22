from collections import deque
from task import Task
class Pause:
    def __await__(self):
        res = yield "paused"
        return res

class EventLoop:
    def __init__(self):
        self.ready = deque()

    def create_task(self, coro):
        task = Task(coro)
        self.ready.append(task)
        return task

    def run(self):
        while self.ready:
            task = self.ready.popleft()
            task.step()
            if not task.done:
                self.ready.append(task)

async def worker(name):
    for i in range(1, 4):
        print(i, name)
        await Pause()

eventloop = EventLoop()

eventloop.create_task(worker("A"))
eventloop.create_task(worker("B"))
eventloop.run()