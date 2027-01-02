"""Check a freshly started exchange. Run in a second terminal:

    python verify.py

Two clients, Alice and Bob, share one book. The checker sends the ten
worksheet actions plus five bad requests, prints every message it receives,
and stops at the first message that is wrong.
"""
import json
import socket
import sys

HOST, PORT = '127.0.0.1', 8765
WAIT = 5   # seconds to wait for each message


class Fail(Exception):
    pass


def connect():
    try:
        s = socket.create_connection((HOST, PORT), timeout=WAIT)
    except OSError:
        sys.exit(f'FAIL | Nothing is listening on {HOST} port {PORT}. '
                 f'Start python exchange.py in another terminal first and wait for Ready.')
    return s, s.makefile('rb')


def line(m):
    return (json.dumps(m) + '\n').encode()


def new(side, p, q, kind='limit'):
    return dict(type='new_order', side=side, price=p, quantity=q, kind=kind)


def cancel(i):
    return dict(type='cancel', order_id=i)


def name(c):
    return 'Alice' if c is A else 'Bob'


def read(c, want):
    try:
        raw = c[1].readline()
    except socket.timeout:
        raise Fail(f'{name(c)} waited {WAIT} s for a {want} message and nothing came')
    if not raw:
        raise Fail(f'the exchange closed {name(c)}\'s connection')
    msg = json.loads(raw)
    print(name(c), msg)
    if msg.get('type') != want:
        raise Fail(f'{name(c)} expected a {want} message')
    return msg


def same(what, got, expected):
    if got != expected:
        raise Fail(f'{what}: expected {expected}, got {got}')


def check(step, c, order_id, bid, ask, fills=(), expired=0):
    """One accepted request: ack, then each fill to both clients, then the quote."""
    a = read(c, 'ack')
    if a.get('ok') is not True:
        raise Fail(f'{step}: the request was rejected ({a.get("error")})')
    if step == 'step 1' and a.get('order_id') != 1:
        raise Fail('the first order did not get ID 1, so the server still has orders '
                   'from an earlier run. Stop it with Ctrl+C, start it again, then rerun')
    same(f'{step} order_id', a.get('order_id'), order_id)
    same(f'{step} expired', a.get('expired'), expired)
    for incoming, resting, p, q in fills:
        for x in (A, B):
            f = read(x, 'fill')
            same(f'{step} fill seen by {name(x)}',
                 [f.get(k) for k in ('incoming', 'resting', 'price', 'quantity')],
                 [incoming, resting, p, q])
    for x in (A, B):
        b = read(x, 'book_update')
        same(f'{step} quote seen by {name(x)}', [b.get('bid'), b.get('ask')], [bid, ask])


def reject(what, c, data):
    c[0].sendall(data)
    a = read(c, 'ack')
    if a.get('ok') is not False:
        raise Fail(f'{what} should be rejected but was accepted')


A, B = connect(), connect()
try:
    # A rejected request also confirms Bob is connected before anything is broadcast.
    reject('malformed JSON from Bob', B, b'bad json\n')
    reject('zero quantity from Alice', A, line(new('buy', 100, 0)))
    first = line(new('sell', 102, 4))
    A[0].sendall(first[:10])                  # one message split across two writes
    A[0].sendall(first[10:])
    check('step 1', A, 1, None, [102, 4])
    A[0].sendall(line(new('sell', 101, 3)) + line(new('sell', 101, 5)))  # two in one write
    check('step 2', A, 2, None, [101, 3])
    check('step 3', A, 3, None, [101, 8])
    reject('Bob cancelling Alice\'s order 3', B, line(cancel(3)))
    B[0].sendall(line(new('buy', 99, 6)))
    check('step 4', B, 4, [99, 6], [101, 8])
    B[0].sendall(line(new('buy', 102, 6)))
    check('step 5', B, 5, [99, 6], [101, 2], [(5, 2, 101, 3), (5, 3, 101, 3)])
    reject('cancelling filled order 2', A, line(cancel(2)))
    A[0].sendall(line(cancel(3)))
    check('step 6', A, 3, [99, 6], [102, 4])
    reject('cancelling order 3 twice', A, line(cancel(3)))
    B[0].sendall(line(new('buy', 0, 6, 'market')))
    check('step 7', B, 6, [99, 6], None, [(6, 1, 102, 4)], 2)
    B[0].sendall(line(new('buy', 99, 2)))
    check('step 8', B, 7, [99, 8], None)
    A[0].sendall(line(new('sell', 98, 7)))
    check('step 9', A, 8, [99, 1], None, [(8, 4, 99, 6), (8, 7, 99, 1)])
    reject('step 10, cancelling filled order 4', B, line(cancel(4)))
except Fail as err:
    print(f'FAIL | {err}')
    sys.exit(1)
finally:
    for s, _ in (A, B):
        s.close()

print('PASS | 9 accepted requests, 6 rejected, 5 trades, final bid 99 x 1')
