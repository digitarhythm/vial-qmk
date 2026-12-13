// Copyright 2026 Hajime Oh-yake (@Hajime Oh-yake)
// SPDX-License-Identifier: GPL-2.0-or-later
//
// デュプレックスマトリクス用アンチゴースト（仕様: keyboards/trek/docs/duplex-antighost-spec.md）
//
// ピンをノード、押下キーを有向辺とみなす。
//   COL2ROW（論理行 r < H）  : 列 c → 行 r
//   ROW2COL（論理行 H + r）  : 行 r → 列 c
// あるキーの辺を除いた raw だけで始点から終点に到達できるなら、そのキーは
// 回り込み（ゴースト）と区別できない＝「説明可能」。

#include <string.h>
#include "duplex_antighost.h"

// 辺 (ex_row, ex_col) を除いた raw で到達できるかを調べる
//   from_col: 始点が列なら true（COL2ROW の辺）、行なら false（ROW2COL の辺）
static bool explained(const matrix_row_t raw[], uint8_t half_rows, uint8_t cols, uint8_t ex_row, uint8_t ex_col) {
    bool    from_col = ex_row < half_rows;
    uint8_t rows_set = 0, cols_set = 0;

    if (from_col) {
        cols_set = (uint8_t)(1u << ex_col);
    } else {
        rows_set = (uint8_t)(1u << (ex_row - half_rows));
    }

    for (;;) {
        uint8_t new_rows = rows_set, new_cols = cols_set;

        // 列 → 行（COL2ROW の辺）
        for (uint8_t r = 0; r < half_rows; r++) {
            matrix_row_t m = raw[r] & cols_set;
            if (r == ex_row) m &= (matrix_row_t)~(1u << ex_col);
            if (m) new_rows |= (uint8_t)(1u << r);
        }
        // 行 → 列（ROW2COL の辺）
        for (uint8_t r = 0; r < half_rows; r++) {
            if (!(rows_set & (1u << r))) continue;
            matrix_row_t m = raw[half_rows + r];
            if (half_rows + r == ex_row) m &= (matrix_row_t)~(1u << ex_col);
            new_cols |= (uint8_t)m;
        }
        new_cols &= (uint8_t)((1u << cols) - 1u);

        if (from_col) {
            if (new_rows & (1u << ex_row)) return true;
        } else {
            if (new_cols & (1u << ex_col)) return true;
        }
        if (new_rows == rows_set && new_cols == cols_set) return false;
        rows_set = new_rows;
        cols_set = new_cols;
    }
}

void duplex_antighost_init(duplex_antighost_t *st) {
    memset(st, 0, sizeof(*st));
}

bool duplex_antighost_filter(duplex_antighost_t *st, const matrix_row_t raw[], matrix_row_t out[], uint8_t half_rows, uint8_t cols) {
    uint8_t rows    = (uint8_t)(half_rows * 2);
    bool    changed = false;

    for (uint8_t row = 0; row < rows; row++) {
        matrix_row_t next_out = 0, next_pending = 0;

        for (uint8_t c = 0; c < cols; c++) {
            matrix_row_t b = (matrix_row_t)(1u << c);

            if (!(raw[row] & b)) continue;                 // R3: 押されていない
            if (st->out[row] & b) {                         // R2: 確定済み
                next_out |= b;
            } else if (explained(raw, half_rows, cols, row, c)) {
                // R4: ゴースト（出力しない・保留も解除）
            } else if (st->pending[row] & b) {              // R5: 2 回続けて確認
                next_out |= b;
            } else {                                        // R5: 1 回目は保留
                next_pending |= b;
            }
        }

        if (next_out != st->out[row]) changed = true;
        st->out[row]     = next_out;
        st->pending[row] = next_pending;
        out[row]         = next_out;
    }
    return changed;
}
