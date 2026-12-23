from collections import deque
from task import Task
from future import Future

import selectors

class Pause:
    def __await__(self):
        res = yield "paused"
        return res

class EventLoop:
    def __init__(self):
        self.ready = deque()
        self.selectors = selectors.DefaultSelector()
    
    def create_future(self):
        return Future(self)

    def create_task(self, coro):
        task = Task(coro)
        self.ready.append(task)
        return task

    async def wait_readable(self, sock):
        future = self.create_future()
        self.selectors.register(sock, selectors.EVENT_READ, future)
        await future

    async def sock_recv(self, sock, size):
        while True:
            try:
                data = sock.recv(size)
                return data
            except BlockingIOError:
                await self.wait_readable(sock)

    async def sock_accept(self, sock):
        while True:
            try:
                client, address = sock.accept()
                client.setblocking(False)
                return client, address
            except BlockingIOError:
                await self.wait_readable(sock)

    def run(self):
        while self.ready or self.selectors.get_map():
            if self.selectors.get_map():
                if self.ready:
                    events = self.selectors.select(0)
                else:
                    events = self.selectors.select(None)
                for key, mask in events:
                    future = key.data
                    self.selectors.unregister(key.fileobj)
                    future.set_result(None)

            if self.ready:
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


if __name__ == "__main__":
    eventloop = EventLoop()
    future = Future(eventloop)

    eventloop.create_task(consumer("1", future))
    eventloop.create_task(consumer("2", future))
    eventloop.create_task(producer(future))

    eventloop.run()
