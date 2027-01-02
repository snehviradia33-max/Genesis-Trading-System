"""Small local exchange for Week 2 Guide 02.

Run from the W2Guide02 folder:
    python exchange.py                          (Python reference engine)
    python exchange.py Rscript reference/book.R (or any engine command)

One shared book per process. Stop with Ctrl+C and start again to reset.
"""
import asyncio
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

HOST, PORT = '127.0.0.1', 8765
MAX_SIZE = 1_000_000
EVENT_WORDS = {'REST', 'FILL', 'EXPIRE', 'CANCEL', 'REJECT'}

# The engine command. Paths that exist are made absolute, because the
# engine runs inside a temporary folder.
command = sys.argv[1:] or [sys.executable, 'reference/book.py']
command = [str(Path(x).resolve()) if Path(x).is_file() else x for x in command]

history = []   # every accepted input row, in arrival order
events = []    # every event the engine has printed so far
owners = {}    # order id (text) -> connection that sent it
clients = set()
lock = asyncio.Lock()


def replay(rows):
    """Run the engine on the whole history. Return (events, book_update)."""
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, 'orders.txt').write_text('\n'.join(rows) + '\n')
        try:
            out = subprocess.run(command, cwd=folder, capture_output=True,
                                 text=True, timeout=10)
        except FileNotFoundError:
            raise RuntimeError(f'cannot start the engine: {command[0]} not found')
        except subprocess.TimeoutExpired:
            raise RuntimeError('the engine took more than 10 seconds')
    if out.returncode:
        raise RuntimeError(f'the engine stopped with exit code {out.returncode}. '
                           f'Its error output: {out.stderr.strip() or "(empty)"}')

    log, levels = [], {'B': Counter(), 'S': Counter()}
    for line in out.stdout.splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == 'OPEN' and len(fields) == 5 and fields[2] in levels:
            _, _, side, price, qty = fields
            levels[side][int(price)] += int(qty)
        elif fields[0] in EVENT_WORDS:
            log.append(fields)
        else:
            raise RuntimeError(f'the engine printed a line the adapter does not '
                               f'understand: "{line}". Put debug output on stderr.')

    def best(side, choose):
        prices = levels[side]
        if prices:
            p = choose(prices)
            return [p, prices[p]]
        return None

    return log, dict(type='book_update', bid=best('B', max), ask=best('S', min))


def prepare(message, client):
    """Check one request. Return (order id, input row) or raise ValueError."""
    if type(message) is not dict:
        raise ValueError('object required')
    kind = message.get('type')

    if kind == 'cancel':
        name = message.get('order_id')
        if type(name) is not int or owners.get(str(name)) is not client:
            raise ValueError('unknown or foreign order')
        return str(name), f'X {name}'

    if kind != 'new_order':
        raise ValueError('unknown type')
    side, price, qty = message.get('side'), message.get('price'), message.get('quantity')
    style = message.get('kind', 'limit')
    if side not in ('buy', 'sell') or style not in ('limit', 'market'):
        raise ValueError('bad side or kind')
    if type(qty) is not int or not 1 <= qty <= MAX_SIZE:
        raise ValueError('bad quantity')
    if style == 'market':
        price_ok = type(price) is int and price == 0
    else:
        price_ok = type(price) is int and 1 <= price <= MAX_SIZE
    if not price_ok:
        raise ValueError('bad price')
    name = str(len(owners) + 1)
    return name, f'{style[0].upper()} {name} {side[0].upper()} {price} {qty}'


def send(writer, obj):
    if not writer.is_closing():
        writer.write((json.dumps(obj, separators=(',', ':')) + '\n').encode())


async def process(raw, writer):
    """Handle one complete line from one client."""
    try:
        name, row = prepare(json.loads(raw.decode()), writer)
    except (ValueError, RecursionError) as err:
        send(writer, dict(type='ack', ok=False, error=str(err)))
        return

    log, book = await asyncio.to_thread(replay, history + [row])
    if log[:len(events)] != events:
        raise RuntimeError('the engine printed different events for old orders. '
                           'It must give the same answer every time it replays.')
    fresh = log[len(events):]
    if not fresh or fresh[0][0] == 'REJECT':
        send(writer, dict(type='ack', ok=False, error='order no longer open'))
        return

    history.append(row)
    events.extend(fresh)
    owners[name] = writer
    expired = sum(int(e[2]) for e in fresh if e[0] == 'EXPIRE')
    send(writer, dict(type='ack', ok=True, order_id=int(name), expired=expired))
    for e in fresh:
        if e[0] == 'FILL':
            _, incoming, resting, price, qty = e
            fill = dict(type='fill', incoming=int(incoming), resting=int(resting),
                        price=int(price), quantity=int(qty))
            for who in {owners[incoming], owners[resting]}:
                send(who, fill)
    for who in clients:
        send(who, book)


async def handle(reader, writer):
    clients.add(writer)
    try:
        while raw := await reader.readline():
            if not raw.endswith(b'\n'):
                break                      # half a line, then the client left
            async with lock:               # one request changes the book at a time
                try:
                    await process(raw, writer)
                except (RuntimeError, ValueError, OSError) as err:
                    print('Engine failure:', err, file=sys.stderr, flush=True)
                    send(writer, dict(type='ack', ok=False, error='engine failure'))
            await writer.drain()
    except (ConnectionError, ValueError):
        pass
    finally:
        clients.discard(writer)
        writer.close()


async def main():
    try:
        server = await asyncio.start_server(handle, HOST, PORT)
    except OSError:
        sys.exit(f'Port {PORT} is busy. Another exchange is probably still running '
                 f'in another terminal. Stop it with Ctrl+C and try again.')
    print(f'Ready on {HOST} port {PORT}. Engine: {" ".join(command)}', flush=True)
    async with server:
        await server.serve_forever()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print('Stopped. The book is cleared.')
