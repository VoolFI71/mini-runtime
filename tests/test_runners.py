import unittest
from unittest.mock import patch

import mini_runtime as mr


class RunnerTests(unittest.TestCase):
    def test_result_and_repeated_runs(self):
        async def main(value):
            await mr.Pause()
            return value

        self.assertEqual(mr.run(main(42)), 42)
        self.assertIsNone(mr.run(main(None)))

    def test_nested_run_preserves_outer_loop(self):
        async def main():
            outer = mr.get_running_loop()
            inner = main()
            try:
                with self.assertRaisesRegex(RuntimeError, "already running"):
                    mr.run(inner)
            finally:
                inner.close()
            self.assertIs(mr.get_running_loop(), outer)

        mr.run(main())

    def test_error_propagates_and_selector_closes(self):
        async def fail():
            raise ValueError("test failure")

        loop = mr.EventLoop()
        with patch("mini_runtime.runners.EventLoop", return_value=loop):
            with patch.object(loop.selector, "close", wraps=loop.selector.close) as close:
                with self.assertRaisesRegex(ValueError, "test failure"):
                    mr.run(fail())
                close.assert_called_once_with()
        with self.assertRaisesRegex(RuntimeError, "no running event loop"):
            mr.get_running_loop()

    def test_failed_task_wakes_waiter_and_does_not_stop_sibling(self):
        error = ValueError("worker failed")

        async def fail():
            await mr.Pause()
            raise error

        async def sibling():
            await mr.Pause()
            return 42

        async def main():
            failed = mr.create_task(fail())
            other = mr.create_task(sibling())
            with self.assertRaises(ValueError) as caught:
                await failed
            self.assertIs(caught.exception, error)
            return await other

        self.assertEqual(mr.run(main()), 42)

    def test_unresolved_future(self):
        async def blocked():
            await mr.get_running_loop().create_future()

        coro = blocked()
        try:
            with self.assertRaisesRegex(RuntimeError, "before the main task completed"):
                mr.run(coro)
        finally:
            coro.close()
