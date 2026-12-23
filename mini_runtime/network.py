import selectors


class IOWait:
    """Tell the scheduler which socket and readiness event to wait for."""

    __slots__ = ("sock", "event")

    def __init__(self, sock, event):
        self.sock = sock
        self.event = event

    def __await__(self):
        yield self


class SocketMixin:
    """Non-blocking socket operations with one-shot readiness waits."""

    async def wait_readable(self, sock):
        await IOWait(sock, selectors.EVENT_READ)

    async def wait_writable(self, sock):
        await IOWait(sock, selectors.EVENT_WRITE)

    async def sock_sendall(self, sock, data):
        remaining = memoryview(data).cast("B")
        while remaining:
            try:
                sent = sock.send(remaining)
            except BlockingIOError:
                pass
            else:
                if sent == 0:
                    raise ConnectionError("Socket closed during send")
                remaining = remaining[sent:]
                continue
            await self.wait_writable(sock)

    async def sock_recv(self, sock, size):
        while True:
            try:
                data = sock.recv(size)
                return data
            except BlockingIOError:
                pass
            await self.wait_readable(sock)

    async def sock_accept(self, sock):
        while True:
            try:
                client, address = sock.accept()
                client.setblocking(False)
                return client, address
            except BlockingIOError:
                pass
            await self.wait_readable(sock)
