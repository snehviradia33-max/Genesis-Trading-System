# Run from the lab folder. Input rows are in arrival order.
book = {}  # id -> [side, price, shares left]
seen = set()
with open("orders.txt") as source:
    for row in source:
        if not row.strip():
            continue
        kind, name, *fields = row.split()
        if kind == "X":
            old = book.pop(name, None)
            if old:
                print("CANCEL", name, old[2])
            else:
                print("REJECT", name)
            continue
        side, price, left = fields
        price, left = int(price), int(left)
        if name in seen:
            print("REJECT", name)
            continue
        seen.add(name)
        buy = side == "B"

        while left:
            # min keeps the earliest order when keys are equal.
            opposite = [i for i in book if book[i][0] != side]
            if not opposite:
                break
            sign = 1 if buy else -1
            best = min(opposite, key=lambda i: sign * book[i][1])
            _, p, available = book[best]
            if kind == "L" and sign * p > sign * price:
                break
            size = min(left, available)
            print("FILL", name, best, p, size)
            left -= size
            book[best][2] -= size
            if not book[best][2]:
                del book[best]

        if left and kind == "L":
            book[name] = [side, price, left]
            print("REST", name, price, left)
        elif left:
            print("EXPIRE", name, left)

for name, order in book.items():
    print("OPEN", name, *order)
