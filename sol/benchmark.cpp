#include "gemv.h"

#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <vector>

using Clock = std::chrono::steady_clock;
using i8 = std::int8_t;
using i32 = std::int32_t;
using i64 = std::int64_t;

struct Candidate {
    const char* name;
    Kernel run;
};

i8 signed_byte(std::size_t n) {
    const auto value = static_cast<int>(n % 256);
    return static_cast<i8>(value < 128 ? value : value - 256);
}

std::vector<i8> fixture(std::size_t n, std::size_t seed) {
    std::vector<i8> result(n);
    for (std::size_t i = 0; i < n; ++i) {
        result[i] = signed_byte(i * 73 + i / 17 + seed * 37);
    }
    return result;
}

std::vector<i32> oracle(const std::vector<i8>& w, const std::vector<i8>& x,
                        std::size_t rows) {
    const auto k = x.size();
    if (k == 0 || k > 65536 || w.size() % k != 0 || w.size() / k != rows) {
        throw std::invalid_argument("invalid GEMV shape");
    }
    std::vector<i32> result(rows);
    for (std::size_t row = 0; row < rows; ++row) {
        i64 sum = 0;
        for (std::size_t col = 0; col < k; ++col) {
            sum += i64(w[row * k + col]) * i64(x[col]);
        }
        if (sum < std::numeric_limits<i32>::min() || sum > std::numeric_limits<i32>::max()) {
            throw std::overflow_error("reference output outside int32");
        }
        result[row] = static_cast<i32>(sum);
    }
    return result;
}

void verify(const Candidate& candidate, const std::vector<i32>& expected,
            const std::vector<i32>& actual, std::size_t k) {
    const auto mismatch = std::mismatch(expected.begin(), expected.end(), actual.begin());
    if (mismatch.first != expected.end()) {
        throw std::runtime_error(std::string(candidate.name) + " k=" + std::to_string(k)
            + " row=" + std::to_string(mismatch.first - expected.begin())
            + " expected=" + std::to_string(*mismatch.first)
            + " actual=" + std::to_string(*mismatch.second));
    }
}

void check_case(const std::vector<Candidate>& candidates, const std::vector<i8>& w,
                const std::vector<i8>& x, std::size_t rows) {
    const auto expected = oracle(w, x, rows);
    for (const auto& candidate : candidates) {
        std::vector<i32> output(rows, std::numeric_limits<i32>::max());
        candidate.run(w.data(), x.data(), output.data(), rows, x.size());
        verify(candidate, expected, output, x.size());
    }
}

void check_kernels(const std::vector<Candidate>& candidates) {
    for (std::size_t k = 1; k <= 65; ++k) {
        const auto w = fixture(3 * k, 19);
        check_case(candidates, w, fixture(k, 7), 3);
        std::vector<i8> x(k);
        for (std::size_t col = 0; col < k; ++col) {
            x[col] = col % 2 == 0 ? -128 : 127;
            check_case(candidates, w, x, 3);
            x[col] = 0;
        }
    }
    for (const std::size_t k : {31, 32, 33, 65504, 65535, 65536}) {
        std::vector<i8> w(5 * k);
        for (std::size_t col = 0; col < k; ++col) {
            w[col] = -128;
            w[k + col] = 127;
            w[2 * k + col] = col % 2 == 0 ? 127 : -127;
            if (col % 17 == 0 || col + 1 == k) {
                w[4 * k + col] = col % 2 == 0 ? -128 : 127;
            }
        }
        check_case(candidates, w, std::vector<i8>(k, -128), 5);
        check_case(candidates, w, std::vector<i8>(k, 127), 5);
    }
    std::vector<i8> pairs(256 * 256);
    std::vector<i8> x(256);
    for (std::size_t col = 0; col < 256; ++col) {
        x[col] = signed_byte(col);
        for (std::size_t row = 0; row < 256; ++row) {
            pairs[row * 256 + col] = signed_byte(row + col);
        }
    }
    check_case(candidates, pairs, x, 256);
}

void benchmark(const std::vector<Candidate>& candidates, const char* suite,
               std::size_t rows, std::size_t k, bool measure) {
    const auto w = fixture(rows * k, 13);
    auto x = fixture(k, 5);
    std::vector<i32> output(rows);

    // Use the same fixed amount of work per candidate and keep each
    // sample long enough for a steady clock, including tiny seed cases.
    const auto calls = measure ? std::clamp(std::size_t{8000000} / (rows * k),
                                             std::size_t{1}, std::size_t{65536}) : 1;
    const int first_trial = measure ? -2 : 0;
    for (int trial = first_trial; trial < 12; ++trial) {
        x[0] = signed_byte(static_cast<std::size_t>(trial < 0 ? 12 - trial : trial) * 23);
        const auto expected = oracle(w, x, rows);
        std::vector<std::size_t> order(candidates.size());
        const auto offset = static_cast<std::size_t>(trial < 0 ? -trial : trial);
        for (std::size_t j = 0; j < order.size(); ++j) {
            order[j] = (j + offset) % order.size();
        }
        if (order.size() > 2 && (offset / order.size()) % 2 == 1) {
            std::reverse(order.begin(), order.end());
        }
        for (std::size_t position = 0; position < order.size(); ++position) {
            const auto& candidate = candidates[order[position]];
            std::fill(output.begin(), output.end(), std::numeric_limits<i32>::max());
            const auto start = Clock::now();
            for (std::size_t repeat = 0; repeat < calls; ++repeat) {
                candidate.run(w.data(), x.data(), output.data(), rows, k);
            }
            const auto elapsed = std::chrono::duration_cast<std::chrono::nanoseconds>(
                Clock::now() - start).count();
            verify(candidate, expected, output, k);
            if (measure && trial >= 0) {
                std::cout << suite << ',' << rows << ',' << k << ',' << trial << ','
                          << position << ',' << candidate.name << ',' << calls << ','
                          << elapsed << '\n';
            }
        }
    }
}

int main(int argc, char** argv) try {
    const bool measure = argc == 1;
    if (!measure && (argc != 2 || std::string(argv[1]) != "--check-only")) {
        std::cerr << "usage: " << argv[0] << " [--check-only]\n";
        return EXIT_FAILURE;
    }

    std::vector<Candidate> candidates{{"scalar", gemv_scalar}, {"auto", gemv_auto}};
    if (const auto avx2 = avx2_kernel()) {
        candidates.push_back({"avx2", avx2});
    }
    std::cerr << "AVX2 " << (candidates.size() == 3 ? "enabled" : "unavailable") << '\n';
    check_kernels(candidates);
    if (measure) {
        std::cout << "suite,rows,k,trial,position,kernel,calls,elapsed_ns\n";
    }
    for (const std::size_t k : {1, 7, 31, 257, 1024, 4096}) {
        benchmark(candidates, "seed", k < 1000 ? 17 : 1024, k, measure);
    }
    benchmark(candidates, "decode", 1024, 4097, measure);
    benchmark(candidates, "decode", 4096, 4096, measure);
    benchmark(candidates, "decode", 11008, 4096, measure);
    std::cerr << "Gemv oracle checks passed\n";
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return EXIT_FAILURE;
}
