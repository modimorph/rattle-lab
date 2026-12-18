#include "gemv.h"

#if defined(__x86_64__) || defined(__i386__)
#include <immintrin.h>

__attribute__((target("avx2")))
static void gemv_avx2(const std::int8_t* w, const std::int8_t* x,
                      std::int32_t* y, std::size_t rows, std::size_t k) {
    for (std::size_t row = 0; row < rows; ++row) {
        const auto* weights = w + row * k;
        auto low = _mm256_setzero_si256();
        auto high = _mm256_setzero_si256();
        std::size_t col = 0;
        for (; col + 32 <= k; col += 32) {
            // Widen signed bytes before multiplying. madd then adds pairs
            // into i32, including (-128 * -128) + (-128 * -128) = 32768.
            const auto wl = _mm_loadu_si128(reinterpret_cast<const __m128i*>(weights + col));
            const auto xl = _mm_loadu_si128(reinterpret_cast<const __m128i*>(x + col));
            const auto wh = _mm_loadu_si128(reinterpret_cast<const __m128i*>(weights + col + 16));
            const auto xh = _mm_loadu_si128(reinterpret_cast<const __m128i*>(x + col + 16));
            low = _mm256_add_epi32(low, _mm256_madd_epi16(
                _mm256_cvtepi8_epi16(wl), _mm256_cvtepi8_epi16(xl)));
            high = _mm256_add_epi32(high, _mm256_madd_epi16(
                _mm256_cvtepi8_epi16(wh), _mm256_cvtepi8_epi16(xh)));
        }
        const auto packed = _mm256_add_epi32(low, high);
        auto reduced = _mm_add_epi32(_mm256_castsi256_si128(packed),
                                     _mm256_extracti128_si256(packed, 1));
        reduced = _mm_hadd_epi32(reduced, reduced);
        reduced = _mm_hadd_epi32(reduced, reduced);
        std::int32_t sum = _mm_cvtsi128_si32(reduced);
        for (; col < k; ++col) {
            sum += std::int32_t(weights[col]) * std::int32_t(x[col]);
        }
        y[row] = sum;
    }
}

Kernel avx2_kernel() {
    return __builtin_cpu_supports("avx2") ? gemv_avx2 : nullptr;
}
#else
Kernel avx2_kernel() {
    return nullptr;
}
#endif
