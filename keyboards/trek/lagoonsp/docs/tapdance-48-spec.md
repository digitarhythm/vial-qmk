# TReK Lagoon SP — タップダンス 48 枠化 仕様書

作成日: 2026-10-31

## 1. 目的

HostOS を有効にしたまま、通常のタップダンスを **32 枠**使えるようにする。
ファームウェアのほかの部分（キーマップ、マトリクス、LED、エンコーダ、HostOS の 16 件）は変更しない。

## 2. 現状と変更後

| 項目 | 現状 | 変更後 |
|---|---|---|
| タップダンス総数 `VIAL_TAP_DANCE_ENTRIES` | 32（未指定のため Vial の既定値。RP2040 の EEPROM が 4,096 バイトなので 32） | **48**（keymap の `config.h` で指定） |
| HostOS `hostOS.count`（`vial.json`） | 16 | 16（変更なし） |
| 通常のタップダンス | `TD(0)`〜`TD(15)` の 16 枠 | `TD(0)`〜`TD(31)` の **32 枠** |
| HostOS の枠 | `TD(16)`〜`TD(31)` = `HOS(0)`〜`HOS(15)` | `TD(32)`〜`TD(47)` = `HOS(0)`〜`HOS(15)` |

```mermaid
flowchart LR
    subgraph Before["現状: 32 枠"]
        B1["TD(0)〜TD(15)<br/>通常 16"] --- B2["TD(16)〜TD(31)<br/>HOS(0)〜HOS(15)"]
    end
    subgraph After["変更後: 48 枠"]
        A1["TD(0)〜TD(31)<br/>通常 32"] --- A2["TD(32)〜TD(47)<br/>HOS(0)〜HOS(15)"]
    end
    Before --> After
```

`HOS(n)` は `TD(HOST_OS_BASE + n)` として計算される（`HOST_OS_BASE = VIAL_TAP_DANCE_ENTRIES - HOST_OS_COUNT`）。
キーマップのソースは `HOS(n)` で書かれているため、番号のずれはビルド時に自動で吸収される。

## 3. EEPROM の見積もり（RP2040、論理サイズ 4,096 バイト）

| 領域 | 計算 | バイト |
|---|---|---:|
| keymap | 6 レイヤー × 8 × 6 × 2 | 576 |
| エンコーダ | 3 × 6 レイヤー × 2 方向 × 2 | 72 |
| タップダンス | 48 × 10 | 480（+160） |
| コンボ / キーオーバーライド / Alt Repeat | 各 32 件（既定値） | 約 900 |
| eeconfig / VIA / QMK Settings | — | 約 100 |
| 合計（マクロ以外） | | 約 2,130 |
| マクロ領域 | 残り | 約 1,960（−160） |

マクロ領域が 100 バイト未満になるとビルドが止まる（`nvm_dynamic_keymap.c:103`）。今回は十分に余裕がある。

## 4. 注意点（利用者向け）

- 書き込むと EEPROM の配置が変わるため、**保存済みの `.vil` のタップダンスと HostOS の設定は位置がずれる**。
  書き込み後は EEPROM をリセットし、キーマップを設定し直すか、`.vil` を読み込み直したうえでタップダンスと HostOS を確認する。
- マクロに使える容量が約 160 バイト減る。

## 5. 受け入れ条件（テスト）

自動テスト: `lagoonsp/tests/test_tapdance.py`

| # | 条件 | 種別 |
|---|---|---|
| L1 | keymap の `config.h` に `#define VIAL_TAP_DANCE_ENTRIES 48` がある | 静的 |
| L2 | `vial.json` の `hostOS.count` が 16 のまま | 静的 |
| L3 | 通常のタップダンス（総数 − HostOS）が 32 枠 | 静的 |
| L4 | keymap の `rules.mk` が `host_os.mk` を include したまま | 静的 |
| L5 | `qmk compile -kb trek/lagoonsp -km default` が成功する（EEPROM 超過や HostOS 枠数の static assert に掛からない） | ビルド |
| L6 | ビルドしたファームに `VIAL_TAP_DANCE_ENTRIES=48` と `HOST_OS_COUNT=16` が反映されている | ビルド |

手動確認（実機）:

| # | 条件 |
|---|---|
| M1 | Vial のタップダンスタブに 32 件（HostOS 対応 GUI の場合。標準 GUI では 48 件）が出る |
| M2 | HostOS タブに 16 件が出て、既存の `HOS(n)` キーが従来どおり動く |
