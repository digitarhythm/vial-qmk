# TReK Symmetria KB2040 版 — Vial + HostOS 仕様書

## 1. 目的

Symmetria（ATmega32u4 / Pro Micro）を、Pro Micro 互換の Adafruit KB2040（RP2040）で動かす。
物理配列・配線・LED は Symmetria と同じ。RP2040 は Flash 2 MB あるため、32u4 版で削った機能を戻す（ユーザー指示 2026-10-20「RP2040 フル構成・6 層・照明タブ有効」）。

```mermaid
flowchart LR
    S["trek/symmetria<br/>ATmega32u4 / caterina<br/>3 層・縮小 QS・効果 4 個"] -->|"同じ配列・配線・LED"| R["trek/symmetria_rp2040<br/>KB2040 (RP2040)<br/>6 層・標準 QS・効果 42 個・VialRGB"]
```

## 2. ピン対応（Pro Micro → KB2040）

QMK の `platforms/chibios/converters/promicro_to_kb2040/_pin_defs.h` と、KB2040 のシルク印刷（`kb2040.jpg`）で確認。keyboard.json には GP 番号を直接書く。

| 用途 | Pro Micro | KB2040 印刷 | RP2040 |
|---|---|---|---|
| 行 0〜3 | D1, D0, D4, C6 | 2, 3, 4, 5 | GP2, GP3, GP4, GP5 |
| 列 0〜3 | F4, F5, F6, F7 | A3, A2, A1, A0 | GP29, GP28, GP27, GP26 |
| 列 4〜6 | B1, B3, B2 | CLK, MI, MO | GP18, GP20, GP19 |
| エンコーダ 1 (A, B) | D7, E6 | 6, 7 | GP6, GP7 |
| エンコーダ 2 (A, B) | B4, B5 | 8, 9 | GP8, GP9 |
| エンコーダ 3 (A, B) | D2, B6 | RX, 10 | GP1, GP10 |
| WS2812 | D3 | TX | GP0（PIO ドライバ `vendor`） |

マトリクスは Symmetria と同じ 8×7 の双方向スキャン（matrix.c は同一内容）。

## 3. 構成

| 項目 | 32u4 版 Symmetria | KB2040 版（本書） |
|---|---|---|
| processor / bootloader | atmega32u4 / caterina | RP2040 / rp2040 |
| VID / PID | 0x1209 / 0x516B | 同じ（ユーザー指示：物理配列が同じため） |
| Vial UID | {0x37,0xD3,0x35,0xC7,0x90,0xF0,0xC9,0xD1} | 同じ |
| レイヤー | 3 | **6**（0〜2 は 32u4 版と同じ、3〜5 は全キー透過） |
| タップダンス | 32 枠（HostOS 16 + 通常 16） | 同じ |
| Combo | 4 枠 | Vial 既定（EEPROM 容量から自動） |
| QMK Settings | 縮小版 4 項目（qmk_settings_slim.c） | **Vial 標準版（全項目）** |
| Key Override / Caps Word / Layer Lock / Repeat Key | 無効 | **有効**（Vial 既定） |
| Bootmagic | 無効 | **有効**（ESC [0,0] を押しながら接続） |
| RGB Matrix 効果 | 4 個 | **42 個（Vial 照明タブで選べる全効果）** |
| Vial 照明タブ | なし（lighting none） | **VialRGB** |
| LED | 48 個、最大輝度 100 | 48 個、**最大輝度 200** |
| エンコーダ分解能 | 4 | 同じ |
| 出力 | .hex | .uf2 |

QMK 本体には 49 効果あるが、PIXEL_FLOW、FLOWER_BLOOMING、RIVERFLOW、STARLIGHT 系 4 個の計 7 個は VialRGB の効果表（quantum/vialrgb_effects.inc）に無く、照明タブから選べないため入れない。

### 3.1 タップ・ホールドの既定値

標準版 QMK Settings は EEPROM 初期化時に Hold on other key press を OFF、Quick tap term を TAPPING_TERM にする。
32u4 版と同じ挙動で始めるため、keymap.c の `eeconfig_init_user()` で次を書き込む（Vial 本体は無改変）。

| qsid | 項目 | 既定値 |
|---|---|---|
| 23 | Hold on other key press | ON |
| 25 | Quick tap term | 0 |

```mermaid
sequenceDiagram
    participant E as eeconfig_init
    participant D as dynamic_keymap_reset
    participant Q as qmk_settings_reset
    participant U as eeconfig_init_user (keymap.c)
    E->>D: eeconfig_init_via()
    D->>Q: 全項目を既定値に (HOOKP OFF)
    E->>U: eeconfig_init_kb() 経由
    U->>Q: qmk_settings_set(23, ON) / (25, 0)
```

注: Vial GUI の「Reset」ボタン（QMK Settings タブ）は Vial 本体の既定（HOOKP OFF）に戻す。EEPROM 全消去（Bootmagic）なら上記の既定で始まる。

## 4. キーマップ

- 0 _BASE / 1 _RAISE / 2 _ADJUST は 32u4 版 Symmetria（= PARALLAX）と同一内容。HostOS の既定値（HOS 0〜6）も同じ。
- 3〜5 は全キー `_______`、エンコーダも透過。

## 5. 削除するファイル（ユーザーの二重確認後に実施）

| ファイル | 理由 |
|---|---|
| keymaps/default/qmk_settings_slim.c | 標準版 QMK Settings と二重定義になりリンクできない |
| trek_symmetria_default.hex.gz | 32u4 用ファームウェア。KB2040 には書けず、取り違えの元になる |

残置: kle.json、kb2040.jpg、.DS_Store。

## 6. テスト（tests/test_vial_hostos.py）

`cd vial-qmk && SYMMETRIA_RP2040_BUILD=1 python3 -I keyboards/trek/symmetria_rp2040/tests/test_vial_hostos.py`

| ID | 内容 |
|---|---|
| T1 | keyboard.json: RP2040 / rp2040、VID/PID 0x1209/0x516B、§2 の GP ピン、WS2812 GP0 vendor、Bootmagic 有効 |
| T2 | レイアウト 51 キー（Symmetria と同じマトリクス位置） |
| T3 | vial.json: PID 0x516B、hostOS 16、lighting vialrgb、8×7 |
| T4 | keymap rules.mk: VIA/VIAL/VIALRGB 有効、HostOS 取り込み、32u4 用の無効化（QMK_SETTINGS など）が残っていない |
| T5 | keymap.c: 6 層、0〜2 層が 32u4 版 Symmetria と同一、3〜5 層は全透過、HostOS 既定値 |
| T6 | keymap config.h: UID が Symmetria と同じ、TD 32、LED 48、最大輝度 200、層 6、VialRGB で選べる 42 効果すべて有効（一覧は quantum/vialrgb_effects.inc から取得） |
| T9 | eeconfig_init_user で qsid 23 = ON、25 = 0 を設定 |
| T10 | LED 対応表が Symmetria と同一（48 個、外側親指 3 個のみ LED なし） |
| T11 | qmk_settings_slim.c と 32u4 用 hex.gz がない、matrix.c は Symmetria の読み取り関数をそのまま使い、アンチゴースト（`duplex_antighost_filter`、半分の行数 MATRIX_ROWS / 2）を通す。rules.mk に duplex_antighost.c |
| T7 | `qmk compile -kb trek/symmetria_rp2040 -km default` 成功 |
| T8 | trek_symmetria_rp2040_default.uf2 が生成される（128,000 B、text 63,748 B。2026-10-20 全 11 件 OK） |

## 7. 実機確認

| ID | 内容 |
|---|---|
| K1 | BOOT ボタンを押しながら接続 → RPI-RP2 に uf2 をコピーして起動 |
| K2 | 全 51 キーの入力（行・列ピンの対応確認） |
| K3 | エンコーダ 3 個の回転方向と 1 クリック 1 回 |
| K4 | LED 48 個の点灯、Vial 照明タブで効果・色・明るさ変更 |
| K5 | Vial: 6 層表示、QMK Settings 全項目、HOOKP が既定 ON |
| K6 | HostOS: Mac / Windows で親指キーが切り替わる |
| K7 | Bootmagic: ESC を押しながら接続でブートローダー |
