# 引き継ぎ: デュプレックスマトリクス アンチゴースト

作成日: 2026-12-13
仕様書: [duplex-antighost-spec.md](duplex-antighost-spec.md)

## 1. 状況サマリ

| 項目 | 状態 |
|---|---|
| 原因調査 | 完了。ファームのバグではなく、デュプレックスマトリクス固有の回り込み（ゴースト）。ダイオードでは防げない |
| 仕様書・テスト | 完了。ユーザーレビュー済み |
| 共通フィルタの実装 | 完了。ホスト上のユニットテスト 104,992 チェック・失敗 0 |
| 5 機種の `matrix.c` / `rules.mk` への組み込み | 完了（**未ビルド**） |
| ファームウェアのビルド | **未実施**（Mac の環境が壊れているため。Ubuntu コンテナで続行する） |
| 実機確認 | **未実施** |
| git 操作 | 何もしていない（コミット・push は指示があるまで行わない） |

```mermaid
flowchart LR
  A["調査・仕様・テスト<br/>✅ 完了"] --> B["実装・組み込み<br/>✅ 完了"]
  B --> C["Ubuntu でビルド<br/>⬜ 次の作業"]
  C --> D["実機確認<br/>⬜"]
  D --> E["uf2 配置・readme 更新<br/>⬜ ユーザー判断"]
```

## 2. 対象と対象外

| 機種 | MCU | 行×列（ピン） | キーマップ | 対象 |
|---|---|---|---|---|
| Lagoon | RP2040 | 4×6 | default | ✅ |
| Lagoon SP | RP2040 | 4×6 | default | ✅ |
| Lettio | RP2040 | 4×6 | default | ✅ |
| Symmetria RP2040 | RP2040 | 4×7 | default | ✅ |
| Tijuana | RP2040 | 5×7 | vial | ✅ |
| Parallax / Symmetria (Pro Micro) / CLAVIS | ATmega32U4 | — | — | ❌ Flash の空きが約 50 バイトで入らない（ユーザー判断で対象外） |

## 3. ゴーストの原理（要約）

論理行 `0..H-1` は COL2ROW（ダイオード 列→行）、論理行 `H..2H-1` は ROW2COL（ダイオード 行→列）。
向きの異なる 3 キーで経路ができると、押していないキーが押下と読まれる。

```mermaid
flowchart LR
  C1["列 c"] -- "A〜G（COL2ROW）" --> R1["行 1"]
  R1 -- "H（ROW2COL）" --> C0["H と同じ列"]
  C0 -- "その列の下段キー（COL2ROW）" --> R2["行 2"]
  C1 -. "ゴースト" .-> R2
```

| 機種 | 再現操作 | ゴースト | 実機 |
|---|---|---|---|
| Lettio | Shift + H + A/S/D/F/G | Z/X/C/V/[2,5] | 確認済み |
| Symmetria RP2040 | Z + H + S/D/F/G | X/C/V/B | 確認済み |
| Lagoon / Lagoon SP | Shift + H + A | Z | 未確認（`ghost_paths.py` による計算結果） |
| Tijuana（vial） | X + H + A | Z | 未確認（`ghost_paths.py` による計算結果） |

## 4. 変更ファイル

すべて vial-qmk 内。

| ファイル | 種別 | 内容 |
|---|---|---|
| `keyboards/trek/duplex_antighost.h` | 新規 | API（`duplex_antighost_init` / `duplex_antighost_filter`） |
| `keyboards/trek/duplex_antighost.c` | 新規 | フィルタ本体。`keyboards/trek` は QMK の VPATH に入るので、各機種から `SRC +=` で使える |
| `keyboards/trek/tests/test_duplex_antighost.c` | 新規 | ホスト用テスト T1〜T12 |
| `keyboards/trek/tests/ghost_paths.py` | 新規 | キーマップからゴースト経路を計算する検証ツール（フィルタなしの状態を計算する） |
| `keyboards/trek/docs/duplex-antighost-spec.md` | 新規 | 仕様書 |
| `keyboards/trek/docs/duplex-antighost-handoff.md` | 新規 | 本書 |
| `{lagoon,lagoonsp,tijuana,symmetria_rp2040,lettio}/matrix.c` | 変更 | raw をローカル配列 `raw_scan` に読み、`duplex_antighost_filter` で `current_matrix` に書く |
| 上記 4 機種（Lettio 以外）の `matrix.c` | 変更 | `unselect_rows` / `init_pins` のループを `MATRIX_ROWS` から `MATRIX_ROWS / 2` に修正（行ピン配列の範囲外アクセスの不具合） |
| `lettio/matrix.c` | 変更 | ジョイスティック押し込み [7,5] はフィルタの後に注入。前回値はフィルタの前に保存 |
| 5 機種の `rules.mk` | 変更 | `SRC += duplex_antighost.c` を追加 |

> `symmetria_rp2040/keymaps/default/config.h` と `trek_symmetria_rp2040_default.uf2` の変更は、
> 今回の作業より前からあったもの（今回は触っていない）。

## 5. フィルタの動作（要約）

1. raw で押されていないキーは直ちに外す
2. 前回出力で押下中のキー（確定済み）はそのまま残す
3. 新しく現れたキーは、そのキーの辺を除いた raw だけで始点から終点へ到達できればゴーストとして捨てる
4. 説明がつかない新規キーは 1 スキャン保留し、次のスキャンでも同じなら出力する（行の読み取り順による競合対策。遅延は 1 スキャン分）

既知の副作用: ゴースト位置のキーを後から本当に押しても入らない／確定済みキーを離しても、ほかのキーで経路が残っている間は押下のまま。

## 6. 続きの作業（Ubuntu コンテナ）

### 6.1 ユニットテスト

vial-qmk のルートで実行する。

```sh
cc -std=c11 -Wall -Wextra -Werror -DDUPLEX_ANTIGHOST_HOST_TEST -I keyboards/trek \
   keyboards/trek/tests/test_duplex_antighost.c keyboards/trek/duplex_antighost.c \
   -o /tmp/test_duplex_antighost && /tmp/test_duplex_antighost
# 期待: "104992 checks, 0 failures"
```

### 6.2 ビルド

```sh
qmk compile -j0 -kb trek/lagoon           -km default
qmk compile -j0 -kb trek/lagoonsp         -km default
qmk compile -j0 -kb trek/symmetria_rp2040 -km default
qmk compile -j0 -kb trek/lettio           -km default
qmk compile -j0 -kb trek/tijuana          -km vial
```

- 想定される警告: `matrix.c` の `read_cols_on_row` / `read_rows_on_col` の戻り値は使わなくなったが、
  `static bool` のままなので警告は出ない想定。もし `-Werror` で問題になれば `void` に変えてよい。
- **Tijuana の既知の問題**: Mac では変更前から `builddefs/common_features.mk: Invalid RGB_MATRIX_DRIVER` で止まった。
  `tijuana/keyboard.json` の `rgb_matrix` に `"max brightness "`（末尾に空白）や `"hue steps"` など、
  スキーマにないキーがあり、`rgb_matrix` ごと無効と判定されている可能性が高い。
  今回の変更とは無関係。修正するかどうかはユーザーの判断待ち。
  - **2026-12-13 修正済み（ユーザー指示）**: 本当の原因はレイアウト座標の負値（`x` 最小 -7.92、`y` 最小 -0.14）で、
    `keyboard.json` 全体がスキーマ違反として読み込まれていなかった。全キーを x +7.92、y +0.14 ずらして 0 以上にし、
    `"hue steps"` → `hue_steps`、`"sat steps"` → `sat_steps` に修正。`"max brightness "` は keymap の
    `RGB_MATRIX_MAXIMUM_BRIGHTNESS 200` と二重定義（`-Werror`）になるため削除し、従来どおり 200 を使う。ビルド成功。

### 6.3 実機確認

| # | 機種 | 操作 | 期待 |
|---|---|---|---|
| M1 | Lettio | Shift + H を押しながら A, S, D, F, G | A〜G の大文字だけ入力され、Z/X/C/V/[2,5] は出ない |
| M2 | Symmetria RP2040 | Z + H を押しながら S, D, F, G | X/C/V/B が出ない |
| M3 | 全機種 | 通常のタイピング・ロールオーバー・修飾キーの組み合わせ | 取りこぼしや反応の遅れがない |
| M4 | Lettio | ジョイスティックの押し込み | 従来どおり [7,5] のキーが出る |
| M5 | 全機種 | エンコーダ・RGB・Vial 接続 | 従来どおり動作する |
| M6 | Lagoon / Lagoon SP | Shift + H + A | Z が出ない |
| M7 | Tijuana | X + H + A | Z が出ない |

### 6.4 完了後（ユーザーの指示があれば）

- 各機種フォルダの `.uf2` を更新し、readme にアンチゴーストの説明を追記する
- git コミット（指示があるまで行わない）

## 7. 参考: Mac の環境で起きていた問題

Ubuntu で作業するなら関係ないが、記録として残す。

| 問題 | 原因 |
|---|---|
| `qmk` が `bad interpreter` | Homebrew の qmk 1.1.8 が、削除された Python を参照している |
| `python` で xcode-select のダイアログが出る | `vial-qmk/venv` は Linux（`/home/ubuntu/...`）で作られた venv。`venv/bin/python` が Apple の中継 `/usr/bin/python3` を指しているため、`python` という名前で Command Line Tools の中を探して失敗する |
| `arm-none-eabi-gcc` の内部エラー | `arm-none-eabi-gcc@8` が必要とする `libisl.23.dylib`（Homebrew の `isl`）がない |

Mac でビルドする場合の対処案: `uv venv --python 3.14 .venv-mac` で Mac 用の venv を別に作り、`uv pip install qmk -r requirements.txt` を実行する。あわせて `brew install isl` を実行し、必要なら `brew reinstall arm-none-eabi-gcc@8 arm-none-eabi-binutils` も行う。

## 8. 補助ツール: `tests/ghost_paths.py`

キーマップ（ベース層）と LAYOUT マクロを読み、押したキーの組み合わせから**フィルタなしの状態で**ゴーストとして読まれるキーを計算する。
実機確認で試す組み合わせを探すのに使う。

```sh
python3 -I keyboards/trek/tests/ghost_paths.py lettio KC_LSFT+KC_H+KC_A        # -> KC_Z[2, 1]
python3 -I keyboards/trek/tests/ghost_paths.py symmetria_rp2040 KC_Z+KC_H+KC_S  # -> KC_X[2, 2]
python3 -I keyboards/trek/tests/ghost_paths.py tijuana --keymap vial KC_X+KC_H+KC_A
python3 -I keyboards/trek/tests/ghost_paths.py lagoon --scan3                  # ゴーストが出る 3 キーの組み合わせを全列挙
```

ゴーストが出る 3 キーの組み合わせの数（`--scan3` の結果）: Lagoon 550、Lagoon SP 591、Lettio 720、Symmetria RP2040 762、Tijuana 980。
