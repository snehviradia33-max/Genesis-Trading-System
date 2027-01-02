"""Manual client. Paste one JSON message per line. Ctrl+C to exit."""
import socket
import sys
import threading

HOST, PORT = '127.0.0.1', 8765


def receive(sock):
    for line in sock.makefile('r'):
        print(line.strip(), flush=True)
    print('The exchange closed the connection. Press Enter to exit.', flush=True)


try:
    sock = socket.create_connection((HOST, PORT))
except OSError:
    sys.exit(f'Nothing is listening on {HOST} port {PORT}. '
             f'Start python exchange.py first and wait for Ready.')

with sock:
    threading.Thread(target=receive, args=(sock,), daemon=True).start()
    print('Connected. Paste one JSON message per line. Ctrl+C to exit.')
    try:
        while True:
            sock.sendall((input() + '\n').encode())
    except (KeyboardInterrupt, EOFError, OSError):
        print('Bye.')
