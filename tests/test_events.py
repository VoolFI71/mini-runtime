import unittest
from concurrent.futures import ThreadPoolExecutor

from mini_runtime import EventLoop, Pause, get_running_loop


class RunningLoopTests(unittest.TestCase):
    def setUp(self):
        self.loop = EventLoop()
        self.addCleanup(self.loop.selector.close)

    def test_loop_visible_only_while_running(self):
        async def worker():
            self.assertIs(get_running_loop(), self.loop)
            await Pause()
            self.assertIs(get_running_loop(), self.loop)

        with self.assertRaisesRegex(RuntimeError, "no running event loop"):
            get_running_loop()
        self.loop.create_task(worker())
        self.loop.run()
        with self.assertRaisesRegex(RuntimeError, "no running event loop"):
            get_running_loop()

    def test_nested_run_keeps_outer_loop(self):
        other = EventLoop()
        self.addCleanup(other.selector.close)

        async def worker():
            for loop in (self.loop, other):
                with self.assertRaisesRegex(RuntimeError, "already running"):
                    loop.run()
                self.assertIs(get_running_loop(), self.loop)

        self.loop.create_task(worker())
        self.loop.run()

    def test_cleanup_after_error(self):
        async def fail():
            raise ValueError("test failure")

        self.loop.create_task(fail())
        with self.assertRaises(ValueError):
            self.loop.run()
        with self.assertRaisesRegex(RuntimeError, "no running event loop"):
            get_running_loop()
        self.loop.run()

    def test_thread_isolation(self):
        async def worker():
            with ThreadPoolExecutor(max_workers=1) as pool:
                with self.assertRaisesRegex(RuntimeError, "no running event loop"):
                    pool.submit(get_running_loop).result(timeout=5)
            self.assertIs(get_running_loop(), self.loop)

        self.loop.create_task(worker())
        self.loop.run()
