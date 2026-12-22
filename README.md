# mini-runtime

A small Python runtime built from scratch to learn how coroutine scheduling works.

## Run

With Python 3.8+ installed, run the demo from the project directory.

```sh
python main.py
```

```text
1 A
1 B
2 A
2 B
3 A
3 B
```

## How it works

The event loop takes a coroutine from the front of a deque and resumes it with `send(None)`. Each worker prints one line and yields control through `await Pause()`. The loop moves suspended coroutines to the back of the queue and drops completed ones when they raise `StopIteration`.

Every suspended coroutine is immediately ready to run again. The loop does not yet support timers or I/O waits.
