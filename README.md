# mini-runtime

A small Python runtime for learning cooperative scheduling and non-blocking TCP I/O.
The runtime uses the standard library and has no dependency on asyncio.

## Run from the repository root

Use Python 3.8 or newer. Each server listens on 127.0.0.1:8888, so run one at a time.

```sh
python -m examples.futures
python -m examples.echo_server
python -m examples.selector_server
python -m unittest discover -s tests
python -m benchmarks.benchmark
```

To install the library for use outside the repository, run `python -m pip install -e .`.

## Structure

- mini_runtime/events.py tracks the current thread's running loop.
- `mini_runtime/loop.py` schedules tasks and polls the selector.
- `mini_runtime/network.py` provides the socket methods inherited by EventLoop.
- `mini_runtime/task.py` advances a coroutine and keeps its return value.
- `mini_runtime/future.py` resumes waiting tasks when a result becomes available.
- `examples/` contains the shared Future demo, TCP echo server and standalone selector demo.
- `benchmarks/` compares the same echo workload on mini-runtime and asyncio.

## How it works

`EventLoop.run()` advances up to 16 ready tasks per iteration. A task that yields through
`Pause` returns to the ready queue. A task waiting on a pending `Future` stays
suspended until the result or exception is set. For socket I/O, the coroutine yields
an `IOWait` request. The selector stores the waiting task directly. On readiness the
loop removes the registration and queues the task to retry the socket operation.

This educational runtime supports one pending selector registration per socket.
Tasks store exceptions and re-raise them when awaited. The run() helper re-raises errors from the main task. Errors in unawaited background tasks can go unnoticed. Timers and cancellation are still pending.
