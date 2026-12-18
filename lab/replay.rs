// Independent Rust smoke check for the full workload or archived six-shape runs.
use std::{env, fs};

fn main() {
    let args: Vec<_> = env::args().collect();
    let legacy = args.len() == 4 && args[3] == "--legacy";
    assert!(args.len() == 3 || legacy, "usage: replay timings.csv picks.txt [--legacy]");
    let csv = fs::read_to_string(&args[1]).unwrap();
    let choices = fs::read_to_string(&args[2]).unwrap();
    let mut rows = csv.lines();
    let mut picks = choices.lines().filter(|s| s.starts_with("pick,"));
    let lanes = [1, 2, 4, 8];
    let shapes = [
        (17, 1), (17, 7), (17, 31), (17, 257), (1024, 1024), (1024, 4096),
        (256, 768), (3072, 768), (768, 3072), (4096, 1024), (1025, 4099),
        (11008, 4096), (4096, 11008),
    ];
    let count = if legacy { 6 } else { shapes.len() };
    for &(m, k) in &shapes[..count] {
        let mut ns = [[0i128; 12]; 4];
        let mut order = lanes;
        for t in 0..12 {
            for lane in order {
                let row = rows.next().expect("missing timing");
                let (key, value) = row.rsplit_once(',').unwrap();
                assert_eq!(key, format!("{m},{k},{t},{lane}"));
                let value = value.parse::<u128>().unwrap();
                assert!(value <= std::time::Duration::MAX.as_nanos());
                let i = lanes.iter().position(|&v| v == lane).unwrap();
                ns[i][t] = value as i128;
            }
            order.rotate_left(1);
        }
        let winner = (0..4).min_by_key(|&i| {
            let mut differences: Vec<_> = (0..8).map(|t| ns[i][t] - ns[0][t]).collect();
            let (_, upper, _) = differences.select_nth_unstable(4);
            let upper = *upper;
            (upper + differences[..4].iter().max().unwrap(), lanes[i])
        }).unwrap();
        let lane = lanes[winner];
        assert_eq!(picks.next().expect("missing selection"), format!("pick,{m},{k},{lane}"));
        println!("m={m} k={k} selected={lane} holdout_ns={:?} baseline_ns={:?}",
                 &ns[winner][8..], &ns[0][8..]);
    }
    assert!(rows.next().is_none() && picks.next().is_none());
}
