#include <algorithm>
#include <fstream>
#include <iostream>
#include <set>
#include <vector>
using namespace std;

struct Order { string id, side; int price, qty; };
int main() {
    ifstream file("orders.txt");
    if (!file) { cerr << "Missing orders.txt" << endl; return 1; }
    vector<Order> book;
    set<string> seen;
    string kind, id, side;
    int price, left;
    while (file >> kind >> id) {
        if (kind == "X") {
            auto j = find_if(book.begin(), book.end(),
                [&](const Order& o) { return o.id == id; });
            if (j == book.end()) cout << "REJECT " << id << endl;
            else {
                cout << "CANCEL " << id << " " << j->qty << endl;
                book.erase(j);
            }
            continue;
        }
        if (!(file >> side >> price >> left)) { cerr << "Bad row for order " << id << endl; return 1; }
        if (!seen.insert(id).second) {
            cout << "REJECT " << id << endl;
            continue;
        }
        bool buy = side == "B";
        while (left > 0) {
            auto best = book.end();
            for (auto j = book.begin(); j != book.end(); ++j) {
                if (j->side == side) continue;
                // Only a strictly better price can jump the queue.
                if (best == book.end() || (buy ? j->price < best->price
                                             : j->price > best->price))
                    best = j;
            }
            if (best == book.end()) break;
            int p = best->price;
            if (kind == "L" && (buy ? p > price : p < price)) break;
            int size = min(left, best->qty);
            cout << "FILL " << id << " " << best->id << " "
                 << p << " " << size << endl;
            left -= size;
            best->qty -= size;
            if (!best->qty) book.erase(best);
        }
        if (left && kind == "L") {
            book.push_back({id, side, price, left});
            cout << "REST " << id << " " << price << " " << left << endl;
        } else if (left) cout << "EXPIRE " << id << " " << left << endl;
    }
    for (auto o : book)
        cout << "OPEN " << o.id << " " << o.side << " "
             << o.price << " " << o.qty << endl;
}
