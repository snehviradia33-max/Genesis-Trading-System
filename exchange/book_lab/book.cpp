
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <set>
#include <sstream>
#include <string>
#include <vector>

using namespace std;

struct Order {
    string id;
    char side;         
    long long price;
    long long shares;   
};

struct Row {            
    char kind;         
    string id;
    char side = 'B';
    long long price = 0, shares = 0;
};

static bool parse_ll(const string& s, long long& out) {
    try {
        size_t used = 0;
        out = stoll(s, &used);
        return used == s.size();
    } catch (...) { return false; }
}

static bool parse_rows(istream& in, vector<Row>& rows, string& err) {
    string line;
    int number = 0;
    while (getline(in, line)) {
        ++number;
        if (!line.empty() && line.back() == '\r') line.pop_back();   
        istringstream tok(line);
        vector<string> p;
        string t;
        while (tok >> t) p.push_back(t);
        if (p.empty()) continue;                                     
        Row r;
        bool ok = false;
        if ((p[0] == "L" || p[0] == "M") && p.size() == 5 && (p[2] == "B" || p[2] == "S")) {
            r.kind = p[0][0]; r.id = p[1]; r.side = p[2][0];
            ok = parse_ll(p[3], r.price) && parse_ll(p[4], r.shares) && r.shares > 0 &&
                 (r.kind == 'M' || r.price > 0);
        } else if (p[0] == "X" && p.size() == 2) {
            r.kind = 'X'; r.id = p[1]; ok = true;
        }
        if (!ok) { err = "Bad row on line " + to_string(number) + ": " + line; return false; }
        rows.push_back(r);
    }
    return true;
}

struct Book {
    vector<Order> waiting;    
    set<string> seen;      
    ostringstream out;

    int best_opposite(char side) const {
        int best = -1;
        for (int i = 0; i < (int)waiting.size(); ++i) {
            if (waiting[i].side == side) continue;
            if (best < 0) best = i;
            else if (side == 'B' && waiting[i].price < waiting[best].price) best = i;
            else if (side == 'S' && waiting[i].price > waiting[best].price) best = i;
        }
        return best;
    }

    void new_order(const Row& r) {
        if (seen.count(r.id)) { out << "REJECT " << r.id << "\n"; return; }
        seen.insert(r.id);
        long long remaining = r.shares;
        while (remaining > 0) {
            int b = best_opposite(r.side);
            if (b < 0) break;                                        
            Order& w = waiting[b];
            if (r.kind == 'L') {                                    
                if (r.side == 'B' && w.price > r.price) break;
                if (r.side == 'S' && w.price < r.price) break;
            }
            long long size = min(remaining, w.shares);
            out << "FILL " << r.id << " " << w.id << " " << w.price << " " << size << "\n";
            remaining -= size;
            w.shares -= size;
            if (w.shares == 0) waiting.erase(waiting.begin() + b);   
        }
        if (remaining > 0) {
            if (r.kind == 'L') {
                waiting.push_back({r.id, r.side, r.price, remaining});
                out << "REST " << r.id << " " << r.price << " " << remaining << "\n";
            } else {
                out << "EXPIRE " << r.id << " " << remaining << "\n";
            }
        }
    }

    void cancel(const string& id) {
        for (size_t i = 0; i < waiting.size(); ++i) {
            if (waiting[i].id == id) {
                out << "CANCEL " << id << " " << waiting[i].shares << "\n";
                waiting.erase(waiting.begin() + i);
                return;
            }
        }
        out << "REJECT " << id << "\n";    
    }
};

int main(int argc, char** argv) {
    string path = argc > 1 ? argv[1] : "orders.txt";
    ifstream file(path);
    if (!file) { cerr << "Missing " << path << "\n"; return 1; }
    vector<Row> rows;
    string err;
    if (!parse_rows(file, rows, err)) { cerr << err << "\n"; return 1; }

    Book book;
    for (const Row& r : rows) {
        if (r.kind == 'X') book.cancel(r.id);
        else book.new_order(r);
    }
    for (const Order& o : book.waiting)
        book.out << "OPEN " << o.id << " " << o.side << " " << o.price << " " << o.shares << "\n";
    cout << book.out.str();
    return 0;
}
