// Daily replay for many stocks. Run from the W2Guide01 folder:
//   rustc reference/replay.rs -o rustdemo
//   ./rustdemo prices.csv weights.csv 0.001 0
// The last two numbers are the fee rate and the slippage rate.
use std::{collections::BTreeMap, env, fs, process};

type Map<T> = BTreeMap<String, T>;  // BTreeMap keeps tickers in A-Z order

fn fail(message: &str) -> ! {
    eprintln!("Error: {}", message);
    process::exit(1);
}

fn read(path: &str) -> String {
    let text = fs::read_to_string(path).unwrap_or_else(|_| fail(&format!("cannot open {}", path)));
    text.trim_start_matches('\u{feff}').to_string()
}

fn number(text: &str) -> f64 {
    text.trim().parse().unwrap_or_else(|_| fail(&format!("not a number: {}", text)))
}

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() != 3 && args.len() != 5 { fail("usage: rustdemo prices.csv weights.csv [fee slippage]"); }
    let (fee, slip) = if args.len() == 5 { (number(&args[3]), number(&args[4])) } else { (0.001, 0.0) };
    if !((0.0..1.0).contains(&fee) && (0.0..1.0).contains(&slip)) { fail("fee and slippage must be between 0 and 1"); }

    let mut prices: Map<Map<(f64, f64)>> = Map::new();  // date -> ticker -> (open, close)
    let mut weights: Map<Map<f64>> = Map::new();        // date -> ticker -> weight
    for line in read(&args[1]).lines().skip(1).filter(|l| !l.trim().is_empty()) {
        let x: Vec<&str> = line.split(',').collect();
        let (o, c) = (number(x[2]), number(x[5]));
        if !(o.is_finite() && c.is_finite() && o > 0.0 && c > 0.0) { fail(&format!("bad price on {} for {}", x[0], x[1])); }
        if prices.entry(x[0].into()).or_default().insert(x[1].into(), (o, c)).is_some() {
            fail(&format!("duplicate row in {}: {} {}", args[1], x[0], x[1]));
        }
    }
    for line in read(&args[2]).lines().skip(1).filter(|l| !l.trim().is_empty()) {
        let x: Vec<&str> = line.split(',').collect();
        let w = number(x[2]);
        if !prices.contains_key(x[0]) { fail(&format!("weights.csv has a date with no prices: {}", x[0])); }
        if w < 0.0 { fail(&format!("negative weight on {}", x[0])); }
        if weights.entry(x[0].into()).or_default().insert(x[1].into(), w).is_some() {
            fail(&format!("duplicate row in {}: {} {}", args[2], x[0], x[1]));
        }
    }
    let Some(first) = prices.values().next() else { fail(&format!("no rows in {}", args[1])) };

    let mut cash = 1000.0;
    let mut held: Map<i64> = first.keys().map(|k| (k.clone(), 0)).collect();
    let mut pending: Map<i64> = Map::new();

    for (day, rows) in &prices {
        if !rows.keys().eq(held.keys()) { fail(&format!("{} should have exactly one price row for each ticker", day)); }

        // Sells first so their cash can pay for the buys.
        for s in [-1i64, 1] {
            for (k, target) in &pending {
                let mut q = target - held[k];
                if s * q <= 0 { continue; }
                let fill = rows[k].0 * (1.0 + s as f64 * slip);
                // Buy only what the cash can pay for, fee included.
                if s > 0 { q = q.min((cash / (fill * (1.0 + fee)) + 1e-10).floor() as i64); }
                if q == 0 { continue; }
                let cost = q.abs() as f64 * fill * fee;
                cash -= q as f64 * fill + cost;
                *held.get_mut(k).unwrap() += q;
                println!("FILL {} {} {} {:.4} {:.4}", day, k, q, fill, cost);
            }
        }

        let equity = cash + held.iter().map(|(k, n)| *n as f64 * rows[k].1).sum::<f64>();
        println!("DAY {} {:.4} {:.4}", day, cash, equity);

        pending.clear();
        if let Some(w) = weights.get(day) {
            if !w.keys().eq(held.keys()) { fail(&format!("weights on {} must list every ticker exactly once", day)); }
            if w.values().sum::<f64>() > 1.0 + 1e-10 { fail(&format!("weights on {} add up to more than 1", day)); }
            // All targets use the same equity, valued at today's close.
            for (k, t) in w {
                pending.insert(k.clone(), (equity * t / rows[k].1 + 1e-10).floor() as i64);
            }
        }
    }
}
