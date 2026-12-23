import socket

from mini_runtime import EventLoop


async def handle_client(loop, client, address):
    print("Connected:", address)
    try:
        while True:
            data = await loop.sock_recv(client, 4096)
            if not data:
                break
            await loop.sock_sendall(client, data)
    except OSError as error:
        print("Client error:", address, error)
    finally:
        client.close()
        print("Disconnected:", address)


async def serve(loop, port=8888):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", port))
        server.listen()
        server.setblocking(False)
        print(f"Listening on 127.0.0.1:{server.getsockname()[1]}", flush=True)

        while True:
            try:
                client, address = await loop.sock_accept(server)
            except (ConnectionAbortedError, ConnectionResetError):
                continue
            loop.create_task(handle_client(loop, client, address))


def main():
    loop = EventLoop()
    loop.create_task(serve(loop))
    try:
        loop.run()
    except KeyboardInterrupt:
        pass
    finally:
        for key in list(loop.selector.get_map().values()):
            loop.selector.unregister(key.fileobj)
            key.fileobj.close()
        loop.selector.close()


if __name__ == "__main__":
    main()
