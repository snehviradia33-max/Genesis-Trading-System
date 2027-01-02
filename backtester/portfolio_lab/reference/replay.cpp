// Daily replay for many stocks. Run from the W2Guide01 folder:
//   g++ -std=c++17 reference/replay.cpp -o demo
//   ./demo prices.csv weights.csv 0.001 0
// The last two numbers are the fee rate and the slippage rate.
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
using namespace std;

struct Row { double open, close; };

[[noreturn]] void fail(const string& message) {
    cerr << "Error: " << message << "\n";
    exit(1);
}

int main(int argc, char** argv) {
    if (argc != 3 && argc != 5) fail("usage: demo prices.csv weights.csv [fee slippage]");
    double fee = argc == 5 ? stod(argv[3]) : 0.001;
    double slip = argc == 5 ? stod(argv[4]) : 0;
    if (!(fee >= 0 && fee < 1 && slip >= 0 && slip < 1)) fail("fee and slippage must be between 0 and 1");

    map<string, map<string, Row>> prices;      // date -> ticker -> open, close
    map<string, map<string, double>> weights;  // date -> ticker -> target weight
    for (int file = 1; file <= 2; file++) {
        ifstream f(argv[file]);
        if (!f) fail(string("cannot open ") + argv[file]);
        string line;
        getline(f, line);  // skip the header
        while (getline(f, line)) {
            if (!line.empty() && line.back() == '\r') line.pop_back();
            if (line.empty()) continue;
            istringstream in(line);
            auto field = [&]() { string x; getline(in, x, ','); return x; };
            string day = field(), name = field();
            double x = stod(field());
            if (file == 1) {
                field(); field();
                double close = stod(field());
                if (prices[day].count(name)) fail("duplicate row in " + string(argv[1]) + ": " + day + " " + name);
                if (!(isfinite(x) && x > 0 && isfinite(close) && close > 0)) fail("bad price on " + day + " for " + name);
                prices[day][name] = {x, close};
            } else {
                if (!prices.count(day)) fail("weights.csv has a date with no prices: " + day);
                if (weights[day].count(name)) fail("duplicate row in " + string(argv[2]) + ": " + day + " " + name);
                if (x < 0) fail("negative weight on " + day);
                weights[day][name] = x;
            }
        }
    }
    if (prices.empty()) fail(string("no rows in ") + argv[1]);

    map<string, long> held, pending;  // std::map keeps tickers in A-Z order
    for (auto& [name, row] : prices.begin()->second) held[name] = 0;
    double cash = 1000;
    cout << fixed << setprecision(4);

    for (auto& [day, rows] : prices) {
        bool same = rows.size() == held.size();
        for (auto& [name, row] : rows) same = same && held.count(name);
        if (!same) fail(day + " should have exactly one price row for each ticker");

        // Sells first so their cash can pay for the buys.
        for (int s : {-1, 1}) for (auto& [k, target] : pending) {
            long q = target - held[k];
            if (s * q <= 0) continue;
            double fill = rows.at(k).open * (1 + s * slip);
            // Buy only what the cash can pay for, fee included.
            if (s > 0) q = min(q, long(floor(cash / (fill * (1 + fee)) + 1e-10)));
            if (q == 0) continue;
            double cost = labs(q) * fill * fee;
            cash -= q * fill + cost;
            held[k] += q;
            cout << "FILL " << day << " " << k << " " << q << " " << fill << " " << cost << "\n";
        }

        double equity = cash;
        for (auto& [k, n] : held) equity += n * rows.at(k).close;
        cout << "DAY " << day << " " << cash << " " << equity << "\n";

        pending.clear();
        if (weights.count(day)) {
            auto& w = weights.at(day);
            bool all = w.size() == rows.size();
            for (auto& [k, row] : rows) all = all && w.count(k);
            if (!all) fail("weights on " + day + " must list every ticker exactly once");
            double total = 0;
            for (auto& [k, row] : rows) total += w.at(k);
            if (total > 1 + 1e-10) fail("weights on " + day + " add up to more than 1");
            // All targets use the same equity, valued at today's close.
            for (auto& [k, row] : rows) pending[k] = long(floor(equity * w.at(k) / row.close + 1e-10));
        }
    }
}
