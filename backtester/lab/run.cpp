// Week 1 lab in C++17: the smallest possible backtester.
//
//   g++ -std=c++17 run.cpp -o demo        (Windows: .\demo.exe)
//   ./demo                                 the practice rule (Rule A)
//   ./demo > actual.txt                    then compare with expected.txt
//   ./demo --prices my.csv --cash 5000 --buy-day 2 --sell-day 4 --shares 10
//
// Output columns: date trade shares fee cash equity simple% log%
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <set>
#include <sstream>
#include <string>
#include <vector>

using namespace std;

struct Day { string date; double open, close; };

static const size_t N_DAYS = 5;

// Strict number parsing for the command line: "abc" or "5x" must be an error, not silently 0 or 5.
static bool parse_int(const string& s, int& out) {
    try { size_t used = 0; out = stoi(s, &used); return used == s.size(); } catch (...) { return false; }
}

// Parse a whole field as a number; reject "12abc" and "" (stod would accept "12abc").
static bool parse_number(const string& s, double& out) {
    try {
        size_t used = 0;
        out = stod(s, &used);
        while (used < s.size() && (s[used] == ' ' || s[used] == '\r')) ++used;
        return used == s.size();
    } catch (...) { return false; }
}

// Read and VALIDATE the whole file before anything is printed.
static bool load_prices(const string& path, vector<Day>& days, string& err) {
    ifstream file(path);
    if (!file) { err = "Missing " + path; return false; }
    string line;
    getline(file, line);                              // skip the header
    while (getline(file, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        istringstream row(line);
        string date, a, b;
        getline(row, date, ',');
        getline(row, a, ',');
        getline(row, b);
        Day d; d.date = date;
        if (!parse_number(a, d.open) || !parse_number(b, d.close)) {
            err = "Bad price on " + date + ": not a number"; return false;
        }
        if (!isfinite(d.open) || !isfinite(d.close) || d.open <= 0 || d.close <= 0) {
            err = "Bad price on " + date; return false;
        }
        days.push_back(d);
    }
    if (days.size() != N_DAYS) {
        err = "Expected exactly 5 days but found " + to_string(days.size()); return false;
    }
    set<string> seen;
    for (size_t i = 0; i < days.size(); ++i) {
        if (!seen.insert(days[i].date).second) {
            err = "Dates must all be different (a date appears more than once)"; return false;
        }
        if (i > 0 && days[i].date < days[i - 1].date) {   // ISO dates sort as text
            err = "Dates must be oldest first"; return false;
        }
    }
    return true;
}

int main(int argc, char** argv) {
    string path = "lab_prices.csv";
    double cash = 1000, rate = 0.001;
    int buy_day = 2, sell_day = 5, qty = 5;
    for (int i = 1; i < argc; ++i) {
        string k = argv[i];
        if (i + 1 >= argc) { cerr << "Missing value for " << k << "\n"; return 1; }
        string v = argv[++i];
        bool ok = true;
        if (k == "--prices") path = v;
        else if (k == "--cash") ok = parse_number(v, cash);
        else if (k == "--buy-day") ok = parse_int(v, buy_day);
        else if (k == "--sell-day") ok = parse_int(v, sell_day);
        else if (k == "--shares") ok = parse_int(v, qty);
        else if (k == "--fee") ok = parse_number(v, rate);
        else { cerr << "Unknown option " << k << "\n"; return 1; }
        if (!ok) { cerr << "Bad value for " << k << ": " << v << "\n"; return 1; }
    }
    if (!(1 <= buy_day && buy_day < sell_day && sell_day <= (int)N_DAYS)) {
        cerr << "Need 1 <= buy-day < sell-day <= 5 (you cannot sell before you buy)\n"; return 1;
    }
    if (qty <= 0) { cerr << "shares must be greater than 0 (selling shares you do not own is not allowed)\n"; return 1; }
    if (!(cash > 0)) { cerr << "cash must be greater than 0\n"; return 1; }
    if (!(rate >= 0 && rate < 1)) { cerr << "fee must be between 0 and 1 (0.001 means 0.1%)\n"; return 1; }

    vector<Day> days;
    string err;
    if (!load_prices(path, days, err)) { cerr << err << "\n"; return 1; }

    int shares = 0;                                   // set ONCE, before the loop
    double previous = 0;
    ostringstream out;                                // buffer: print nothing if we stop early
    out << fixed << setprecision(2);
    for (size_t i = 0; i < days.size(); ++i) {
        int day = (int)i + 1;
        const Day& d = days[i];
        int trade = 0;                                // reset every day
        if (day == buy_day) trade = qty;              // positive = buy
        if (day == sell_day) trade = -shares;         // negative = sell everything held
        double fee = abs(trade) * d.open * rate;      // abs keeps the fee positive on sells
        double new_cash = cash - trade * d.open - fee;
        if (new_cash < -1e-9) {
            cerr << "Not enough cash on " << d.date << ": need "
                 << fixed << setprecision(2) << trade * d.open + fee
                 << ", have " << cash << "\n";
            return 1;
        }
        cash = new_cash;
        shares += trade;
        double equity = cash + shares * d.close;
        out << d.date << " " << trade << " " << shares << " " << fee << " "
            << cash << " " << equity << " ";
        if (day == 1) out << "NA NA";                 // no yesterday on day 1
        else {
            double ratio = d.close / previous;        // today's return FIRST ...
            out << 100 * (ratio - 1) << " " << 100 * log(ratio);
        }
        out << "\n";
        previous = d.close;                           // ... THEN save today's close
    }
    cout << out.str();
    return 0;
}
