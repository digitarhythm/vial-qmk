// Copyright 2026 Hajime Oh-yake (@Hajime Oh-yake)
// SPDX-License-Identifier: GPL-2.0-or-later
//
// duplex_antighost のホスト用テスト（仕様: keyboards/trek/docs/duplex-antighost-spec.md 6 章）
//
//   cc -std=c11 -Wall -Wextra -DDUPLEX_ANTIGHOST_HOST_TEST -I keyboards/trek \
//      keyboards/trek/tests/test_duplex_antighost.c keyboards/trek/duplex_antighost.c \
//      -o /tmp/test_duplex_antighost && /tmp/test_duplex_antighost
//
// テストは「物理的に押しているキー」から電気的なスキャン結果（ゴースト込み）を
// 推移閉包で計算して raw とし、フィルタの出力を検証する。

#include <stdio.h>
#include <string.h>
#include "duplex_antighost.h"

#define MAXR DUPLEX_ANTIGHOST_MAX_ROWS

static int failures = 0;
static int checks   = 0;

#define CHECK(cond, ...)                                     \
    do {                                                     \
        checks++;                                            \
        if (!(cond)) {                                       \
            failures++;                                      \
            printf("  FAIL %s:%d: ", __func__, __LINE__);    \
            printf(__VA_ARGS__);                             \
            printf("\n");                                    \
        }                                                    \
    } while (0)

typedef struct {
    uint8_t r, c;
} key_t;

// ---- 電気モデル: 押下キー → スキャン結果 -------------------------------------
// ノード番号: 行 r = r、列 c = 8 + c
static void electrical_scan(const key_t *pressed, int n, uint8_t H, uint8_t C, matrix_row_t raw[]) {
    bool adj[16][16];
    memset(adj, 0, sizeof(adj));
    for (int i = 0; i < n; i++) {
        uint8_t r = pressed[i].r, c = pressed[i].c;
        if (r < H) {
            adj[8 + c][r] = true; // COL2ROW: 列 → 行
        } else {
            adj[r - H][8 + c] = true; // ROW2COL: 行 → 列
        }
    }
    // 推移閉包（Warshall）
    for (int k = 0; k < 16; k++)
        for (int i = 0; i < 16; i++)
            for (int j = 0; j < 16; j++)
                if (adj[i][k] && adj[k][j]) adj[i][j] = true;

    memset(raw, 0, sizeof(matrix_row_t) * MAXR);
    for (uint8_t r = 0; r < H; r++)
        for (uint8_t c = 0; c < C; c++) {
            if (adj[8 + c][r]) raw[r] |= (matrix_row_t)(1u << c);
            if (adj[r][8 + c]) raw[H + r] |= (matrix_row_t)(1u << c);
        }
}

static bool bit(const matrix_row_t m[], key_t k) {
    return (m[k.r] >> k.c) & 1u;
}

// 押下キーでスキャンを 1 回行い、フィルタを通す
static bool scan(duplex_antighost_t *st, const key_t *pressed, int n, uint8_t H, uint8_t C, matrix_row_t out[]) {
    matrix_row_t raw[MAXR];
    electrical_scan(pressed, n, H, C, raw);
    return duplex_antighost_filter(st, raw, out, H, C);
}

// raw を直接与えてフィルタを通す（行の読み取り順による競合の再現用）
static bool scan_raw(duplex_antighost_t *st, const key_t *keys, int n, uint8_t H, uint8_t C, matrix_row_t out[]) {
    matrix_row_t raw[MAXR];
    memset(raw, 0, sizeof(raw));
    for (int i = 0; i < n; i++) raw[keys[i].r] |= (matrix_row_t)(1u << keys[i].c);
    return duplex_antighost_filter(st, raw, out, H, C);
}

// ---- 機種ごとのキー位置 ----------------------------------------------------------
// Lettio: H=4, C=6
static const key_t L_SHIFT = {2, 0}, L_H = {5, 0}, L_RSHIFT = {6, 4};
static const key_t L_ROW1[5] = {{1, 1}, {1, 2}, {1, 3}, {1, 4}, {1, 5}}; // A S D F G
static const key_t L_ROW2[5] = {{2, 1}, {2, 2}, {2, 3}, {2, 4}, {2, 5}}; // Z X C V K25
static const key_t L_F = {1, 4}, L_GHOST_R2C = {6, 0};
// Symmetria: H=4, C=7
static const key_t S_SHIFT = {2, 0}, S_H = {5, 1}, S_Z = {2, 1}, S_S = {1, 2}, S_X = {2, 2};

// ---- テスト ----------------------------------------------------------------------
static void t1_single_key_confirmed_on_second_scan(void) {
    duplex_antighost_t st;
    duplex_antighost_init(&st);
    matrix_row_t out[MAXR];
    key_t k[] = {{1, 1}};
    scan(&st, k, 1, 4, 6, out);
    CHECK(!bit(out, k[0]), "1 スキャン目は保留されるはず");
    scan(&st, k, 1, 4, 6, out);
    CHECK(bit(out, k[0]), "2 スキャン目で出力されるはず");
}

static void t2_lettio_shift_h_then_row1(void) {
    for (int i = 0; i < 5; i++) {
        duplex_antighost_t st;
        duplex_antighost_init(&st);
        matrix_row_t out[MAXR];
        key_t base[] = {L_SHIFT, L_H};
        scan(&st, base, 2, 4, 6, out);
        scan(&st, base, 2, 4, 6, out);
        key_t all[] = {L_SHIFT, L_H, L_ROW1[i]};
        for (int s = 0; s < 3; s++) scan(&st, all, 3, 4, 6, out);
        CHECK(bit(out, L_SHIFT) && bit(out, L_H), "Shift と H は出力されるはず (i=%d)", i);
        CHECK(bit(out, L_ROW1[i]), "[1,%d] は出力されるはず", L_ROW1[i].c);
        CHECK(!bit(out, L_ROW2[i]), "ゴースト [2,%d] は出力されないはず", L_ROW2[i].c);
    }
}

static void t3_race_ghost_read_before_supporting_key(void) {
    duplex_antighost_t st;
    duplex_antighost_init(&st);
    matrix_row_t out[MAXR];
    key_t base[] = {L_SHIFT, L_H};
    scan(&st, base, 2, 4, 6, out);
    scan(&st, base, 2, 4, 6, out);
    // 行 1 を読んだ時点では A が未接触、行 2 を読む直前に A が接触 → Z だけ読める
    key_t race[] = {L_SHIFT, L_H, L_ROW2[0]};
    scan_raw(&st, race, 3, 4, 6, out);
    CHECK(!bit(out, L_ROW2[0]), "競合スキャンで Z が出力されてはいけない");
    key_t all[] = {L_SHIFT, L_H, L_ROW1[0]};
    for (int s = 0; s < 3; s++) {
        scan(&st, all, 3, 4, 6, out);
        CHECK(!bit(out, L_ROW2[0]), "競合後も Z が出力されてはいけない (scan %d)", s);
    }
    CHECK(bit(out, L_ROW1[0]), "A は出力されるはず");
}

static void t4_all_new_in_same_scan(void) {
    duplex_antighost_t st;
    duplex_antighost_init(&st);
    matrix_row_t out[MAXR];
    key_t all[] = {L_SHIFT, L_H, L_ROW1[0]};
    for (int s = 0; s < 3; s++) scan(&st, all, 3, 4, 6, out);
    CHECK(bit(out, L_SHIFT) && bit(out, L_H) && bit(out, L_ROW1[0]), "実押下の 3 キーは出力されるはず");
    CHECK(!bit(out, L_ROW2[0]), "ゴースト Z は出力されないはず");
}

static void t5_established_key_is_kept(void) {
    duplex_antighost_t st;
    duplex_antighost_init(&st);
    matrix_row_t out[MAXR];
    key_t z[] = {L_ROW2[0]};
    scan(&st, z, 1, 4, 6, out);
    scan(&st, z, 1, 4, 6, out);
    CHECK(bit(out, L_ROW2[0]), "Z が確定するはず");
    key_t all[] = {L_ROW2[0], L_SHIFT, L_H, L_ROW1[0]};
    for (int s = 0; s < 3; s++) scan(&st, all, 4, 4, 6, out);
    CHECK(bit(out, L_ROW2[0]), "確定済みの Z は押下のままのはず");
    CHECK(bit(out, L_ROW1[0]) && bit(out, L_SHIFT) && bit(out, L_H), "Shift, H, A は出力されるはず");
}

static void t6_release_is_immediate(void) {
    duplex_antighost_t st;
    duplex_antighost_init(&st);
    matrix_row_t out[MAXR];
    key_t k[] = {L_ROW1[0], L_H};
    scan(&st, k, 2, 4, 6, out);
    scan(&st, k, 2, 4, 6, out);
    CHECK(bit(out, L_ROW1[0]) && bit(out, L_H), "2 キーが確定するはず");
    scan(&st, k, 1, 4, 6, out); // H を離す
    CHECK(!bit(out, L_H), "離した H は即座に外れるはず");
    CHECK(bit(out, L_ROW1[0]), "A は押下のままのはず");
    scan(&st, NULL, 0, 4, 6, out);
    CHECK(!bit(out, L_ROW1[0]), "離した A は即座に外れるはず");
}

static void t7_symmetria(void) {
    duplex_antighost_t st;
    duplex_antighost_init(&st);
    matrix_row_t out[MAXR];
    key_t zhs[] = {S_Z, S_H, S_S};
    for (int s = 0; s < 3; s++) scan(&st, zhs, 3, 4, 7, out);
    CHECK(bit(out, S_Z) && bit(out, S_H) && bit(out, S_S), "Z, H, S は出力されるはず");
    CHECK(!bit(out, S_X), "ゴースト X は出力されないはず");

    duplex_antighost_init(&st);
    key_t shs[] = {S_SHIFT, S_H, S_S};
    matrix_row_t raw[MAXR];
    electrical_scan(shs, 3, 4, 7, raw);
    for (int s = 0; s < 3; s++) scan(&st, shs, 3, 4, 7, out);
    CHECK(memcmp(raw, out, sizeof(matrix_row_t) * 8) == 0, "ゴーストのない組み合わせは raw がそのまま出力されるはず");
    CHECK(bit(out, S_SHIFT) && bit(out, S_H) && bit(out, S_S), "Shift, H, S は出力されるはず");
}

static void t8_row2col_side_ghost(void) {
    duplex_antighost_t st;
    duplex_antighost_init(&st);
    matrix_row_t out[MAXR];
    key_t k[] = {L_RSHIFT, L_F, L_H};
    matrix_row_t raw[MAXR];
    electrical_scan(k, 3, 4, 6, raw);
    CHECK(bit(raw, L_GHOST_R2C), "前提: 電気モデルで [6,0] がゴーストになるはず");
    for (int s = 0; s < 3; s++) scan(&st, k, 3, 4, 6, out);
    CHECK(bit(out, L_RSHIFT) && bit(out, L_F) && bit(out, L_H), "右 Shift, F, H は出力されるはず");
    CHECK(!bit(out, L_GHOST_R2C), "ゴースト [6,0] は出力されないはず");
}

static void t9_five_half_rows_seven_cols(void) {
    duplex_antighost_t st;
    duplex_antighost_init(&st);
    matrix_row_t out[MAXR];
    // 列 6 → 行 4 (C2R [4,6])、行 4 → 列 3 (R2C [9,3])、列 3 → 行 0 (C2R [0,3]) ⇒ ゴースト [0,6]
    key_t k[] = {{4, 6}, {9, 3}, {0, 3}};
    key_t ghost = {0, 6};
    matrix_row_t raw[MAXR];
    electrical_scan(k, 3, 5, 7, raw);
    CHECK(bit(raw, ghost), "前提: 電気モデルで [0,6] がゴーストになるはず");
    for (int s = 0; s < 3; s++) scan(&st, k, 3, 5, 7, out);
    CHECK(bit(out, k[0]) && bit(out, k[1]) && bit(out, k[2]), "実押下の 3 キーは出力されるはず");
    CHECK(!bit(out, ghost), "ゴースト [0,6] は出力されないはず");
}

static void t10_return_value(void) {
    duplex_antighost_t st;
    duplex_antighost_init(&st);
    matrix_row_t out[MAXR];
    key_t k[] = {{0, 0}};
    CHECK(!scan(&st, k, 1, 4, 6, out), "保留中は出力が変わらないので false");
    CHECK(scan(&st, k, 1, 4, 6, out), "確定したスキャンは true");
    CHECK(!scan(&st, k, 1, 4, 6, out), "変化なしは false");
    CHECK(scan(&st, NULL, 0, 4, 6, out), "離したスキャンは true");
    CHECK(!scan(&st, NULL, 0, 4, 6, out), "変化なしは false");
}

static void t11_normal_rollover(void) {
    duplex_antighost_t st;
    duplex_antighost_init(&st);
    matrix_row_t out[MAXR];
    key_t k[] = {L_ROW1[0], L_ROW1[1], {4, 3}};
    for (int s = 0; s < 2; s++) scan(&st, k, 3, 4, 6, out);
    CHECK(bit(out, k[0]) && bit(out, k[1]) && bit(out, k[2]), "ゴースト経路のない同時押しは全て出力されるはず");
}

// 押すだけ（離さない）のランダム列では、出力は常に物理押下の部分集合になる
static void t12_random_presses_never_output_ghosts(void) {
    uint32_t seed = 12345u;
    const uint8_t shapes[3][2] = {{4, 6}, {4, 7}, {5, 7}};
    for (int trial = 0; trial < 3000; trial++) {
        uint8_t H = shapes[trial % 3][0], C = shapes[trial % 3][1];
        duplex_antighost_t st;
        duplex_antighost_init(&st);
        matrix_row_t out[MAXR];
        key_t pressed[12];
        int n = 0;
        for (int step = 0; step < 6; step++) {
            seed = seed * 1103515245u + 12345u;
            key_t k = {(uint8_t)((seed >> 8) % (2 * H)), (uint8_t)((seed >> 16) % C)};
            pressed[n++] = k;
            for (int s = 0; s < 2; s++) {
                scan(&st, pressed, n, H, C, out);
                for (uint8_t r = 0; r < 2 * H; r++)
                    for (uint8_t c = 0; c < C; c++) {
                        if (!((out[r] >> c) & 1u)) continue;
                        bool real = false;
                        for (int i = 0; i < n; i++) real |= (pressed[i].r == r && pressed[i].c == c);
                        CHECK(real, "trial %d: 押していない [%d,%d] が出力された", trial, r, c);
                        if (!real) return;
                    }
            }
        }
    }
}

int main(void) {
    t1_single_key_confirmed_on_second_scan();
    t2_lettio_shift_h_then_row1();
    t3_race_ghost_read_before_supporting_key();
    t4_all_new_in_same_scan();
    t5_established_key_is_kept();
    t6_release_is_immediate();
    t7_symmetria();
    t8_row2col_side_ghost();
    t9_five_half_rows_seven_cols();
    t10_return_value();
    t11_normal_rollover();
    t12_random_presses_never_output_ghosts();
    printf("%d checks, %d failures\n", checks, failures);
    return failures ? 1 : 0;
}
