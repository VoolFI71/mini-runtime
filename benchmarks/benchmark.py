"""Local TCP echo benchmark. Run with python -m benchmarks.benchmark."""
import asyncio
import math
import statistics
import subprocess
import sys
import threading
import time

from examples.echo_server import serve
from mini_runtime import EventLoop


def run_server(runtime):
    # Measure only the server process, excluding client CPU time.
    def cpu_monitor():
        for _ in sys.stdin:
            print("CPU", time.process_time(), flush=True)

    threading.Thread(target=cpu_monitor, daemon=True).start()
    if runtime == "mini":
        loop = EventLoop()
        loop.create_task(serve(loop, port=0))
        loop.run()
    else:
        async def start():
            await serve(asyncio.get_running_loop(), port=0)

        asyncio.run(start())


def cpu_time(proc):
    proc.stdin.write("cpu\n")
    proc.stdin.flush()
    for line in proc.stdout:
        if line.startswith("CPU "):
            return float(line.split()[1])
    raise RuntimeError("Server exited")


async def measure(runtime, clients, duration=1.5):
    proc = subprocess.Popen(
        [sys.executable, "-u", "-B", "-m", "benchmarks.benchmark", runtime],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    )
    connections = []
    try:
        port = int(proc.stdout.readline().strip().split(":")[-1])
        for _ in range(clients):
            connections.append(await asyncio.open_connection("127.0.0.1", port))

        async def exchange(reader, writer, payload):
            writer.write(payload)
            await writer.drain()
            if await reader.readexactly(len(payload)) != payload:
                raise ValueError("Echo mismatch")

        async def load(i, reader, writer, stop):
            payload = bytes([i]) * 64
            samples = []
            while time.perf_counter() < stop:
                before = time.perf_counter()
                await exchange(reader, writer, payload)
                samples.append((time.perf_counter() - before) * 1000)
            return samples

        async def batch(stop):
            return await asyncio.gather(*(
                load(i, reader, writer, stop)
                for i, (reader, writer) in enumerate(connections)
            ))

        await batch(time.perf_counter() + 0.3)
        cpu = cpu_time(proc)
        start = time.perf_counter()
        groups = await batch(start + duration)
        elapsed = time.perf_counter() - start
        usage = (cpu_time(proc) - cpu) / elapsed * 100
        samples = sorted(x for group in groups for x in group)
        latencies = [samples[math.ceil(len(samples) * q) - 1] for q in (.5, .95, .99)]
        return len(samples) / elapsed, *latencies, usage
    finally:
        for _, writer in connections:
            writer.close()
        if proc.poll() is None:
            proc.terminate()
        proc.wait(timeout=5)
        proc.stdin.close()
        proc.stdout.close()


async def benchmark():
    print("runtime clients RPS p50_ms p95_ms p99_ms server_CPU_percent")
    for n in (1, 16, 64):
        results = {"mini": [], "asyncio": []}
        for trial in range(3):
            for name in reversed(results) if trial % 2 else results:
                row = await asyncio.wait_for(measure(name, n), timeout=12)
                results[name].append(row)
        for name, rows in results.items():
            print(name, n, *(round(statistics.median(col), 3) for col in zip(*rows)), flush=True)


def main():
    if len(sys.argv) > 1:
        run_server(sys.argv[1])
    else:
        asyncio.run(benchmark())


if __name__ == "__main__":
    main()
