# デュプレックスマトリクス アンチゴースト仕様書

対象: TReK Lagoon / Lagoon SP / Tijuana / Symmetria RP2040 / Lettio（いずれも RP2040、vial-qmk）

対象外: ATmega32U4 の Parallax / Symmetria (Pro Micro) / CLAVIS。Flash の空きが 50 バイト前後しかなく、
アンチゴーストを入れられないため（2026-12-13 ユーザー判断）。

## 1. 背景

上記の全機種（対象外の 32U4 機も含む）は同一の `matrix.c` によるデュプレックスマトリクスを採用している。

- 行ピン H 本 × 列ピン C 本
- 論理行 `0 .. H-1`: COL2ROW（行を LOW 駆動し列を読む）。ダイオードは **列→行** 方向
- 論理行 `H .. 2H-1`: ROW2COL（列を LOW 駆動し行を読む）。ダイオードは **行→列** 方向
  - 論理行 `H + r` の列 `c` のキーは、ピン上は行 `r`・列 `c` の間にある

同じピン対に逆向きダイオードが並ぶため、向きの異なる 3 つ以上のキーが押されると
ダイオードの順方向だけを通る回り込み経路ができ、押していないキーが押下と読まれる（ゴースト）。
ダイオードでは防げない回路上の性質である。

### 1.1 実例（Lettio: Shift + H + A → Z）

```mermaid
flowchart LR
  C1["列 1（読取中・プルアップ）"] -- "A: K11<br/>列→行" --> R1["行 1"]
  R1 -- "H: K50<br/>行→列" --> C0["列 0"]
  C0 -- "Shift: K20<br/>列→行" --> R2["行 2（スキャン中・LOW）"]
  C1 -. "ゴースト Z: K21" .-> R2
```

Symmetria では H が列 1 にあるため、同じ列にある Z を押しながら H + S を押すと X がゴーストになる（実機で確認済み）。

## 2. モデル

ピンをノード、押されたキーを有向辺とするグラフで表す。

| キー | 辺 |
|---|---|
| 論理行 `r`（`r < H`）列 `c`（COL2ROW） | 列 `c` → 行 `r` |
| 論理行 `H + r` 列 `c`（ROW2COL） | 行 `r` → 列 `c` |

スキャンで読める値 = 「その辺の始点から終点へ、押されたキーの辺をたどって到達できるか」。
したがって、あるキー `e` について **`e` 自身を除いた押下キーだけで始点→終点に到達できる** なら、
`e` は電気的にゴーストと区別できない（「説明可能」と呼ぶ）。

## 3. 要件

| ID | 要件 |
|---|---|
| R1 | 生スキャン結果（raw）を入力し、ゴーストを除いた行列（out）を出力する純粋なフィルタとして実装する（ハード非依存でホスト上テスト可能） |
| R2 | 前回 out で押下中かつ今回 raw でも押下中のキー（確定済みキー）は、説明可能であってもそのまま出力する |
| R3 | raw で押されていないキーは直ちに out から外す（チャタリングは後段の debounce が担う） |
| R4 | 新しく現れたキーが説明可能なら、ゴーストとして出力しない |
| R5 | 新しく現れた説明不能なキーは 1 スキャン保留し、次のスキャンでも raw に存在し説明不能であれば出力する。<br/>（同一スキャン内で行の読み取り順により「ゴーストが支えるキーより先に読まれる」競合を防ぐため。遅延は 1 スキャン分 ≒ 1ms 未満） |
| R6 | 行ピン数 H ≤ 8、列ピン数 C ≤ 8 の任意の構成で動作する（Tijuana は H=5, C=7） |
| R7 | 戻り値は out が前回から変化したかどうか（`matrix_scan_custom` の戻り値として使う） |
| R8 | 各機種の `matrix.c` は raw をローカル配列に読み、フィルタを通した結果を `current_matrix` に書く。<br/>Lettio のジョイスティック押し込み [7,5]（GP13 直結、マトリクス外）はフィルタの後に注入する |
| R9 | 既存 `matrix.c` の `unselect_rows` / `init_pins` が `MATRIX_ROWS` 回ループし、行ピン配列の範囲外（未定義の 0 番ピン）を操作している不具合を `MATRIX_ROWS / 2` に修正する（Lettio は修正済み） |

### 3.1 処理の流れ

```mermaid
flowchart TD
  S["matrix_scan_custom"] --> RAW["COL2ROW / ROW2COL スキャン → raw"]
  RAW --> F{"キー e は raw で押下?"}
  F -- いいえ --> OFF["out から外す・保留解除 (R3)"]
  F -- はい --> EST{"前回 out で押下中?"}
  EST -- はい --> KEEP["そのまま出力 (R2)"]
  EST -- いいえ --> EXP{"e を除いた raw で<br/>始点→終点に到達できる?"}
  EXP -- はい --> GHOST["ゴースト: 出力しない・保留解除 (R4)"]
  EXP -- いいえ --> PEND{"前回スキャンで保留中?"}
  PEND -- はい --> ON["出力 (R5)"]
  PEND -- いいえ --> HOLD["保留に登録・まだ出力しない (R5)"]
```

## 4. 制約・既知の副作用

- ゴーストと実押下は電気的に区別できないため、ゴースト経路を閉じる位置のキーを **後から本当に押しても入力されない**
  （例: Lettio で Shift + H + A を押したまま Z を押す）。
- 確定済みキーを離しても、ほかのキーで回り込み経路が残っている間は押下のまま読まれる（離した扱いにならない）。
  経路を作っているキーのどれかを離すと解除される。
- 全キーの押下が 1 スキャン分遅れる（R5）。

## 5. インタフェース

共有ファイル `keyboards/trek/duplex_antighost.{h,c}`（`keyboards/trek` は QMK の VPATH に含まれるため、
各機種の `rules.mk` に `SRC += duplex_antighost.c` を追加するだけで使える）。

```c
typedef struct {
    matrix_row_t out[DUPLEX_ANTIGHOST_MAX_ROWS];      // 前回出力
    matrix_row_t pending[DUPLEX_ANTIGHOST_MAX_ROWS];  // 保留中の新規キー
} duplex_antighost_t;

void duplex_antighost_init(duplex_antighost_t *st);
bool duplex_antighost_filter(duplex_antighost_t *st, const matrix_row_t raw[],
                             matrix_row_t out[], uint8_t half_rows, uint8_t cols);
```

## 6. テスト

`keyboards/trek/tests/test_duplex_antighost.c`（ホストの cc でビルドして実行）

```sh
cc -std=c11 -Wall -Wextra -DDUPLEX_ANTIGHOST_HOST_TEST -I keyboards/trek \
   keyboards/trek/tests/test_duplex_antighost.c keyboards/trek/duplex_antighost.c \
   -o /tmp/test_duplex_antighost && /tmp/test_duplex_antighost
```

| ID | 内容 | 要件 |
|---|---|---|
| T1 | 単独キー: 1 スキャン目は保留、2 スキャン目で出力 | R5 |
| T2 | Lettio: Shift + H 確定後に A〜G → A〜G のみ出力、Z/X/C/V/K25 は出ない | R4 |
| T3 | 競合: ゴースト Z が A より 1 スキャン先に読まれても Z は出ない | R5 |
| T4 | 同一スキャンで Shift, H, A とゴースト Z が同時に現れても Z は出ない | R4, R5 |
| T5 | 先に Z を確定させてから Shift + H + A → Z は押下のまま | R2 |
| T6 | 離したキーは即座に外れる | R3 |
| T7 | Symmetria: Z + H + S → X は出ない / Shift + H + S はゴーストなしで全キー出力 | R4 |
| T8 | ROW2COL 側のゴースト（Lettio: 右 Shift + H + F → [6,0]）も出ない | R4 |
| T9 | H=5, C=7（Tijuana）で行 4・列 6 を含むゴーストを除去 | R6 |
| T10 | 戻り値: 変化したスキャンだけ true | R7 |
| T11 | 説明不能な 2 キーの同時押し（通常のロールオーバー）は両方出力 | R4, R5 |
| T12 | ランダムに 1 キーずつ押し足す 3000 通り（4×6 / 4×7 / 5×7）で、出力が常に物理押下の部分集合 | R2, R4, R5 |
