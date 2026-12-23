from mini_runtime import EventLoop, Future, Pause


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


def main():
    eventloop = EventLoop()
    future = Future(eventloop)

    eventloop.create_task(consumer("1", future))
    eventloop.create_task(consumer("2", future))
    eventloop.create_task(producer(future))

    eventloop.run()


if __name__ == "__main__":
    main()
