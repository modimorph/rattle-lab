// Independent Rust smoke check for the full workload or archived six-shape runs.
use std::{env, fs};

fn main() {
    let args: Vec<_> = env::args().collect();
    let legacy = args.len() == 4 && args[3] == "--legacy";
    let archived = legacy || (args.len() == 4 && args[3] == "--projections");
    assert!(args.len() == 3 || archived,
            "usage: replay timings.csv picks.txt [--legacy|--projections]");
    let csv = fs::read_to_string(&args[1]).unwrap();
    let choices = fs::read_to_string(&args[2]).unwrap();
    let mut rows = csv.lines();
    let mut picks = choices.lines().filter(|s| s.starts_with("pick,"));
    let configs = [(1,1), (1,2), (1,4), (1,8), (2,1), (2,2), (4,1), (4,2)];
    let configs = &configs[..if archived { 4 } else { 8 }];
    let trials = if archived { 12 } else { 16 };
    let label = |(tile, lane): (usize, usize)| {
        if archived { lane.to_string() } else { format!("{tile},{lane}") }
    };
    let shapes = [
        (17, 1), (17, 7), (17, 31), (17, 257), (1024, 1024), (1024, 4096),
        (256, 768), (3072, 768), (768, 3072), (4096, 1024), (1025, 4099),
        (11008, 4096), (4096, 11008),
    ];
    let count = if legacy { 6 } else { shapes.len() };
    for &(m, k) in &shapes[..count] {
        let mut ns = vec![vec![0i128; trials]; configs.len()];
        let mut order: Vec<_> = (0..configs.len()).collect();
        for t in 0..trials {
            for &i in &order {
                let row = rows.next().expect("missing timing");
                let (key, value) = row.rsplit_once(',').unwrap();
                assert_eq!(key, format!("{m},{k},{t},{}", label(configs[i])));
                let value = value.parse::<u128>().unwrap();
                assert!(value <= std::time::Duration::MAX.as_nanos());
                ns[i][t] = value as i128;
            }
            order.rotate_left(1);
        }
        let winner = (0..configs.len()).min_by_key(|&i| {
            let mut differences: Vec<_> = (0..8).map(|t| ns[i][t] - ns[0][t]).collect();
            let (_, upper, _) = differences.select_nth_unstable(4);
            let upper = *upper;
            (upper + differences[..4].iter().max().unwrap(), i)
        }).unwrap();
        let lane = label(configs[winner]);
        assert_eq!(picks.next().expect("missing selection"), format!("pick,{m},{k},{lane}"));
        println!("m={m} k={k} selected={lane} holdout_ns={:?} baseline_ns={:?}",
                 &ns[winner][8..], &ns[0][8..]);
    }
    assert!(rows.next().is_none() && picks.next().is_none());
}
