from collections import deque
from task import Task
from future import Future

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
            if not task.done and not task.waiting:
                self.ready.append(task)

async def consumer(name, future):
    print("Ожидаю результат")
    result = await future
    print(name, result)

async def producer(future):
    print("Начинаем")
    await Pause()
    await Pause()
    future.set_result(42)
    print("Завершаем")


eventloop = EventLoop()
future = Future(eventloop)

eventloop.create_task(consumer("1", future))
eventloop.create_task(consumer("2", future))
eventloop.create_task(producer(future))

eventloop.run()
