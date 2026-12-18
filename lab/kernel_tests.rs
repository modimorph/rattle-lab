// Rust-only checks appended to the dialect-stripped source for rustc --test.
#[test]
fn tail_sweep() {
    check_kernels();
}

#[test]
fn signed_limits_and_long_tails() {
    for k in 65528..=65536 {
        let x = vec![i8::MIN; k];
        let mut w = vec![i8::MIN; k];
        w.extend(vec![i8::MAX; k]);
        w.extend((0..k).map(|i| if i % 2 == 0 { -128 } else { 127 }));
        let expected = oracle(&w, &x, 3);
        assert_eq!(expected[0], 16384 * k as i32);
        assert_eq!(expected[1], -16256 * k as i32);
        for lanes in [1, 2, 4, 8] {
            let mut y = [i32::MIN; 5];
            gemv(&w, &x, &mut y[1..4], lanes);
            assert_eq!(&y[1..4], expected.as_slice());
            assert_eq!((y[0], y[4]), (i32::MIN, i32::MIN));
        }
    }
}

#[test]
fn invalid_inputs_rejected_before_writes() {
    use std::panic::{catch_unwind, AssertUnwindSafe};
    let x = vec![0; 65537];
    for lanes in [1, 2, 4, 8] {
        for (weights, k) in [(0, 0), (3, 4), (5, 4), (8, 4), (65537, 65537)] {
            let mut y = [42];
            assert!(catch_unwind(AssertUnwindSafe(|| {
                gemv(&x[..weights], &x[..k], &mut y, lanes)
            })).is_err());
            assert_eq!(y, [42]);
        }
        gemv(&[], &[1], &mut [], lanes);
    }
    for lanes in [0, 3, 5, 6, 7, 9, usize::MAX] {
        assert!(catch_unwind(|| gemv(&[1], &[1], &mut [0], lanes)).is_err());
    }
    // A wrapping rows * k would incorrectly match zero weights.
    assert!(!valid_shape(0, 2, usize::MAX / 2 + 1));
}

#[test]
fn extreme_fixture_closed_forms() {
    for k in (1..=24).chain(65528..=65536) {
        let w = extreme_rows(k);
        let n = k as i32;
        let mut sparse = 0;
        for c in (0..k).step_by(17) {
            sparse += if c % 2 == 0 { 16384 } else { -16256 };
        }
        if (k - 1) % 17 != 0 {
            sparse += if k % 2 == 1 { 16384 } else { -16256 };
        }
        assert_eq!(oracle(&w, &vec![-128; k], 5),
            [16384 * n, -16256 * n, -16256 * (n % 2), 0, sparse]);
    }
}

#[test]
fn byte_pair_coverage() {
    let (w, x) = byte_pairs();
    assert_eq!((w.len(), x.len()), (65536, 256));
    let mut seen = vec![false; 65536];
    for (&weight, &input) in w.iter().zip(x.iter().cycle()) {
        let index = u16::from_be_bytes([weight as u8, input as u8]) as usize;
        assert!(!seen[index]);
        seen[index] = true;
    }
    assert!(seen.into_iter().all(|hit| hit));
}

#[test]
fn balanced_rounds_and_distinct_inputs() {
    for (start, rounds) in [(12, 4), (0, 8), (8, 4)] {
        let mut counts = [[0; 4]; 4];
        for t in start..start + rounds {
            let mut seen = [false; 4];
            for slot in 0..4 {
                let i = candidate(t, slot);
                assert!(!seen[i]);
                seen[i] = true;
                counts[slot][i] += 1;
            }
        }
        assert_eq!(counts, [[rounds / 4; 4]; 4]);
    }
    for k in [1, 7, 31, 257, 1024, 4096] {
        let mut inputs = std::collections::HashSet::new();
        for t in 0..16 {
            assert!(inputs.insert(trial_input(k, t)));
        }
    }
}

#[test]
fn paired_selection_ties_and_outliers() {
    assert_eq!(select_lanes(&[[0; 4]; 8]), 1);
    assert_eq!(select_lanes(&[[9, 8, 8, 8]; 8]), 2);
    // Independent medians favor 2 (10 vs 59). Paired deltas favor 4 (-1 vs 0).
    let mut samples = [[10, 10, 9, 12]; 8];
    for t in 4..8 {
        samples[t] = [110, 110, 109, 112];
    }
    samples[4][1] = 10;
    assert_eq!(select_lanes(&samples), 4);
    let mut noisy = [[100, 101, 99, 98]; 8];
    noisy[0][3] = std::time::Duration::MAX.as_nanos() as i128;
    assert_eq!(select_lanes(&noisy), 8);
}

#[test]
fn projection_budget_boundaries() {
    for k in 1..=65536 {
        let max = (PAYLOAD_LIMIT - k) / (k + 8);
        for m in [0, 1, max, max + 1, usize::MAX] {
            let bytes = m as u128 * k as u128 + k as u128 + 8 * m as u128;
            assert_eq!(fits_workload(m, k), m > 0 && bytes <= PAYLOAD_LIMIT as u128);
        }
    }
    for k in [0, 65537, usize::MAX] {
        assert!(!fits_workload(1, k));
    }
    for (m, k) in [(usize::MAX / 2 + 1, 2), (769, 65536), (0, 1)] {
        assert!(std::panic::catch_unwind(|| measure_shape(m, k, true)).is_err());
    }
}

#[test]
fn projection_stream_and_row_boundaries() {
    for seed in [13, 29] {
        assert_eq!(weights(8192, seed, false), fixture(8192, seed));
        let w = weights(4096 * 34, seed, true);
        assert_eq!(w, weights(w.len(), seed, true));
        assert_eq!(w.chunks_exact(4096).collect::<std::collections::HashSet<_>>().len(), 34);
        for k in [768, 1024, 3072, 4096, 4099, 11008] {
            let x = trial_input(k, 8);
            let mut inputs = std::collections::HashSet::new();
            for t in 0..16 {
                assert!(inputs.insert(trial_input(k, t)));
            }
            let expected: Vec<i64> = w[..9*k].chunks_exact(k).map(|row| {
                row.iter().zip(&x).map(|(&a, &b)| i64::from(a) * i64::from(b)).sum()
            }).collect();
            for lane in [1, 2, 4, 8] {
                let mut y = [i32::MAX; 11];
                gemv(&w[..9*k], &x, &mut y[1..10], lane);
                assert_eq!((y[0], y[10]), (i32::MAX, i32::MAX));
                assert!(y[1..10].iter().map(|&v| i64::from(v)).eq(expected.iter().copied()));
            }
        }
    }
    assert_ne!(weights(4096, 13, true), weights(4096, 29, true));
}
