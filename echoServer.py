import socket
import threading

HOST = "0.0.0.0"
PORT = 4000


def handle_client(conn, addr):
    print(f"Client connected: {addr}")

    try:
        while True:
            data = conn.recv(1024)
            if not data:
                break  # client disconnected

            message = data.decode(errors="ignore").strip()
            print(f"{addr}: {message}")

            conn.sendall(f"echo: {message}\n".encode())

    except Exception as e:
        print(f"Error with {addr}: {e}")

    finally:
        conn.close()
        print(f"Client disconnected: {addr}")


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()

    print(f"Server listening on port {PORT}")

    while True:
        conn, addr = server.accept()
        thread = threading.Thread(
            target=handle_client,
            args=(conn, addr),
            daemon=True
        )
        thread.start()


if __name__ == "__main__":
    main()
