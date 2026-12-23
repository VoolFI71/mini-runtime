import selectors


class SocketMixin:
    """Socket operations using the event loop's selector and futures."""

    async def wait_readable(self, sock):
        future = self.create_future()
        self.selector.register(sock, selectors.EVENT_READ, future)
        await future

    async def wait_writable(self, sock):
        future = self.create_future()
        self.selector.register(sock, selectors.EVENT_WRITE, future)
        await future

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
