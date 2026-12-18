#include "gemv.h"

#ifndef GEMV_NAME
#define GEMV_NAME gemv_auto
#endif

void GEMV_NAME(const std::int8_t* w, const std::int8_t* x, std::int32_t* y,
               std::size_t rows, std::size_t k) {
    for (std::size_t row = 0; row < rows; ++row) {
        const auto* weights = w + row * k;
        std::int32_t sum = 0;
        for (std::size_t col = 0; col < k; ++col) {
            sum += std::int32_t(weights[col]) * std::int32_t(x[col]);
        }
        y[row] = sum;
    }
}
