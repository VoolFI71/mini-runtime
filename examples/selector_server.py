import selectors
import socket


def accept_client(selector, server):
    try:
        client, address = server.accept()
    except (BlockingIOError, ConnectionAbortedError, ConnectionResetError):
        return

    try:
        client.setblocking(False)
        selector.register(client, selectors.EVENT_READ, data=address)
    except OSError as error:
        client.close()
        print("Registration failed:", address, error)
        return
    print("Connected:", address)


def read_client(selector, client, address):
    try:
        data = client.recv(4096)
    except BlockingIOError:
        return
    except OSError as error:
        print("Read error:", address, error)
    else:
        if data:
            print("Received:", address, data)
            return

    # EOF or a socket error ends this connection.
    selector.unregister(client)
    client.close()
    print("Disconnected:", address)


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server, selectors.DefaultSelector() as selector:
        server.bind(("127.0.0.1", 8888))
        server.listen()
        server.setblocking(False)
        selector.register(server, selectors.EVENT_READ)

        try:
            while True:
                for key, mask in selector.select():
                    if key.fileobj is server:
                        accept_client(selector, server)
                    else:
                        read_client(selector, key.fileobj, key.data)
        except KeyboardInterrupt:
            pass
        finally:
            for key in list(selector.get_map().values()):
                selector.unregister(key.fileobj)
                if key.fileobj is not server:
                    key.fileobj.close()


if __name__ == "__main__":
    main()
