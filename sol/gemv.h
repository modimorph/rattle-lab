#pragma once

#include <cstddef>
#include <cstdint>

// Row-major, signed bytes. The harness limits k to 65536, so every partial
// sum is in [-2^30, 2^30]. y must be disjoint from the two read-only inputs.
using Kernel = void (*)(const std::int8_t*, const std::int8_t*, std::int32_t*,
                        std::size_t, std::size_t);

void gemv_scalar(const std::int8_t*, const std::int8_t*, std::int32_t*,
                 std::size_t, std::size_t);
void gemv_auto(const std::int8_t*, const std::int8_t*, std::int32_t*,
               std::size_t, std::size_t);
Kernel avx2_kernel();
