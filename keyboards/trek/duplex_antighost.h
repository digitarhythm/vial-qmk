// Copyright 2026 Hajime Oh-yake (@Hajime Oh-yake)
// SPDX-License-Identifier: GPL-2.0-or-later
//
// デュプレックスマトリクス用アンチゴースト（仕様: keyboards/trek/docs/duplex-antighost-spec.md）
//   論理行 0 .. half_rows-1           : COL2ROW（列 c → 行 r の辺）
//   論理行 half_rows .. 2*half_rows-1 : ROW2COL（行 r → 列 c の辺）
#pragma once

#include <stdbool.h>
#include <stdint.h>

#ifdef DUPLEX_ANTIGHOST_HOST_TEST
typedef uint8_t matrix_row_t;
#else
#    include "matrix.h"
#endif

#define DUPLEX_ANTIGHOST_MAX_HALF_ROWS 8
#define DUPLEX_ANTIGHOST_MAX_ROWS (DUPLEX_ANTIGHOST_MAX_HALF_ROWS * 2)

typedef struct {
    matrix_row_t out[DUPLEX_ANTIGHOST_MAX_ROWS];     // 前回出力（確定済みキー）
    matrix_row_t pending[DUPLEX_ANTIGHOST_MAX_ROWS]; // 1 スキャン保留中の新規キー
} duplex_antighost_t;

void duplex_antighost_init(duplex_antighost_t *st);

// raw: 生スキャン結果（2*half_rows 行）、out: フィルタ後の行列（2*half_rows 行）
// 戻り値: out が前回から変化したら true
bool duplex_antighost_filter(duplex_antighost_t *st, const matrix_row_t raw[], matrix_row_t out[], uint8_t half_rows, uint8_t cols);
