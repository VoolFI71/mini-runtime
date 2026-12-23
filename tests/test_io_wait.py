import selectors
import socket
import unittest
from unittest.mock import patch

import mini_runtime as mr


class IOWaitTests(unittest.TestCase):
    def setUp(self):
        self.loop = mr.EventLoop()
        self.addCleanup(self.loop.selector.close)
        # Fail instead of hanging if a regression leaves a reader suspended.
        select = self.loop.selector.select

        def bounded_select(timeout):
            events = select(2 if timeout is None else timeout)
            if timeout is None and not events:
                self.fail("Timed out waiting for a socket event")
            return events

        self.loop.selector.select = bounded_select
        self.reader, self.writer = socket.socketpair()
        for sock in (self.reader, self.writer):
            sock.setblocking(False)
            self.addCleanup(sock.close)

    def test_direct_read_wait_and_await_task(self):
        async def peer(reader, value):
            key = self.loop.selector.get_key(self.reader)
            self.assertIs(key.data, reader)
            self.assertEqual(key.events, selectors.EVENT_READ)
            self.assertTrue(reader.waiting)
            await self.loop.sock_sendall(self.writer, value)
            return await reader

        with patch.object(self.loop, "create_future", side_effect=AssertionError):
            for value in (b"a", b"b"):
                reader = self.loop.create_task(self.loop.sock_recv(self.reader, 1))
                sender = self.loop.create_task(peer(reader, value))
                self.loop.run()
                self.assertIsNone(sender.exception)
                self.assertEqual(sender.result, value)
                self.assertFalse(self.loop.selector.get_map())

    def test_writable_retries_partial_send(self):
        class Writer:
            attempts = 0

            def fileno(inner):
                return self.writer.fileno()

            def send(inner, data):
                inner.attempts += 1
                if inner.attempts == 1:
                    return self.writer.send(data[:1])
                if inner.attempts == 2:
                    raise BlockingIOError
                return self.writer.send(data)

        writer = Writer()
        task = self.loop.create_task(self.loop.sock_sendall(writer, b"abc"))
        self.loop.run()
        self.assertIsNone(task.exception)
        self.assertTrue(task.done)
        self.assertEqual(self.reader.recv(3), b"abc")
        self.assertFalse(self.loop.selector.get_map())

    def test_duplicate_wait_does_not_replace_first_reader(self):
        async def duplicate():
            try:
                await self.loop.wait_readable(self.reader)
            except KeyError:
                return "rejected"

        first = self.loop.create_task(self.loop.sock_recv(self.reader, 1))
        second = self.loop.create_task(duplicate())
        self.loop.create_task(self.loop.sock_sendall(self.writer, b"x"))
        self.loop.run()
        self.assertEqual(second.result, "rejected")
        self.assertEqual(first.result, b"x")