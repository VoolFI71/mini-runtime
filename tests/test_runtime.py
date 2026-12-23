import socket
import unittest

from mini_runtime import EventLoop, Pause


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.loop = EventLoop()
        self.addCleanup(self.loop.selector.close)

    def test_round_robin(self):
        order = []

        async def worker(name):
            for _ in range(2):
                order.append(name)
                await Pause()
            return name

        a = self.loop.create_task(worker("A"))
        b = self.loop.create_task(worker("B"))
        self.loop.run()
        self.assertEqual(order, ["A", "B", "A", "B"])
        self.assertEqual((a.result, b.result), ("A", "B"))

    def test_shared_future(self):
        future = self.loop.create_future()

        async def consumer():
            return await future

        a = self.loop.create_task(consumer())
        b = self.loop.create_task(consumer())
        self.loop.run()
        self.assertEqual(future.waiters, [a, b])
        future.set_result(0)
        self.loop.run()
        self.assertTrue(a.done and b.done)
        self.assertEqual((a.result, b.result), (0, 0))
        with self.assertRaises(RuntimeError):
            future.set_result(1)

    def test_socket_wakeup(self):
        reader, writer = socket.socketpair()
        with reader, writer:
            reader.setblocking(False)
            writer.setblocking(False)
            task = self.loop.create_task(self.loop.sock_recv(reader, 1))
            self.loop.create_task(self.loop.sock_sendall(writer, b"x"))
            self.loop.run()
            self.assertEqual(task.result, b"x")
            self.assertFalse(self.loop.selector.get_map())

    def test_partial_send(self):
        class SlowSocket:
            def __init__(self):
                self.data = bytearray()

            def send(self, view):
                chunk = view[:2]
                self.data.extend(chunk)
                return len(chunk)

        sock = SlowSocket()
        self.loop.create_task(self.loop.sock_sendall(sock, b"hello"))
        self.loop.run()
        self.assertEqual(sock.data, b"hello")

