import socket

from main import EventLoop


async def handle_client(loop, client, address):
    print("Connected:", address)
    try:
        while True:
            data = await loop.sock_recv(client, 4096)
            if not data:
                break
            print("Received:", address, data)
    except OSError as error:
        print("Read error:", address, error)
    finally:
        client.close()
        print("Disconnected:", address)


async def serve(loop):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", 8888))
        server.listen()
        server.setblocking(False)
        print("Listening on 127.0.0.1:8888")

        while True:
            try:
                client, address = await loop.sock_accept(server)
            except (ConnectionAbortedError, ConnectionResetError):
                continue
            loop.create_task(handle_client(loop, client, address))


if __name__ == "__main__":
    loop = EventLoop()
    loop.create_task(serve(loop))
    try:
        loop.run()
    except KeyboardInterrupt:
        pass
    finally:
        for key in list(loop.selectors.get_map().values()):
            loop.selectors.unregister(key.fileobj)
            key.fileobj.close()
        loop.selectors.close()
