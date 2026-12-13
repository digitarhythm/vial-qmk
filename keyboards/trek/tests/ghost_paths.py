#!/usr/bin/env python3
"""デュプレックスマトリクスのゴースト経路を計算する検証ツール
（keyboards/trek/docs/duplex-antighost-spec.md 2 章のモデル）。

キーマップ（keymaps/<km>/keymap.c の最初の層）と LAYOUT マクロ（keymaps/<km>/config.h）を読み、
押したキーの組み合わせから、電気的にゴーストとして読まれるキーを列挙する。
アンチゴーストのフィルタは通さない（フィルタなしでどのキーが化けるかを調べるためのもの）。

使い方（どのディレクトリからでも実行できる）:
    python3 -I keyboards/trek/tests/ghost_paths.py lettio KC_LSFT+KC_H+KC_A
    python3 -I keyboards/trek/tests/ghost_paths.py symmetria_rp2040 KC_Z+KC_H+KC_S KC_LSFT+KC_H+KC_S
    python3 -I keyboards/trek/tests/ghost_paths.py tijuana --keymap vial KC_LSFT+KC_H+KC_A
    python3 -I keyboards/trek/tests/ghost_paths.py lagoon --scan3   # ゴーストが出る 3 キーの組み合わせを全列挙

キーは、ベース層に書かれているキーコードの文字列で指定する（同じキーコードが複数あれば最初のもの）。
"""
import argparse
import itertools
import re
import sys
from pathlib import Path

TREK_DIR = Path(__file__).resolve().parents[1]


def split_args(body):
    """カンマ区切りを括弧の深さを見て分割する"""
    keys, depth, cur = [], 0, ""
    for ch in body:
        if ch == "," and depth == 0:
            keys.append(cur.strip())
            cur = ""
            continue
        depth += ch == "("
        depth -= ch == ")"
        cur += ch
    keys.append(cur.strip())
    return keys


def load(kb, km):
    """{(row, col): keycode} と論理行数を返す"""
    kbdir = TREK_DIR / kb
    cfg = (kbdir / "keymaps" / km / "config.h").read_text(encoding="utf-8")
    m = re.search(r"#define LAYOUT\(\s*\\(.*?)\)\s*\\(.*?)\n\s*\}\s*\n", cfg, re.S)
    if not m:
        sys.exit(f"{kb}/keymaps/{km}/config.h に LAYOUT マクロが見つからない")
    key_name = re.compile(r"[Kk][0-9A-Za-z]{2}")  # K00 / k84 など（KC_NO は 4 文字なので外れる）
    args = re.findall(r"\b[Kk][0-9A-Za-z]{2}\b", m.group(1))
    rows = re.findall(r"\{([^{}]*)\}", m.group(2))
    pos = {}
    for r, row in enumerate(rows):
        for c, t in enumerate(x.strip() for x in row.split(",")):
            if key_name.fullmatch(t):
                pos[t] = (r, c)

    src = (kbdir / "keymaps" / km / "keymap.c").read_text(encoding="utf-8")
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    body = src[src.index("keymaps[][MATRIX_ROWS]"):]
    body = body[body.index("LAYOUT(") + 7:]
    depth, i = 1, 0
    while depth:
        depth += body[i] == "("
        depth -= body[i] == ")"
        i += 1
    keys = split_args(re.sub(r"//[^\n]*", "", body[: i - 1]))
    if len(keys) != len(args):
        sys.exit(f"キー数が LAYOUT の引数と合わない: keymap={len(keys)} LAYOUT={len(args)}")
    return {pos[a]: k for a, k in zip(args, keys)}, len(rows)


def scan(pressed, half_rows, cols):
    """押したキー集合から、電気的に読まれるキー集合（ゴースト込み）を返す"""
    edges = set()
    for r, c in pressed:
        edges.add((("C", c), ("R", r)) if r < half_rows else (("R", r - half_rows), ("C", c)))

    def reach(a, b):
        seen, stack = {a}, [a]
        while stack:
            n = stack.pop()
            for x, y in edges:
                if x == n and y not in seen:
                    seen.add(y)
                    stack.append(y)
        return b in seen

    out = set()
    for r in range(2 * half_rows):
        for c in range(cols):
            a, b = (("C", c), ("R", r)) if r < half_rows else (("R", r - half_rows), ("C", c))
            if reach(a, b):
                out.add((r, c))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("keyboard", help="keyboards/trek 以下のフォルダ名（例: lettio）")
    ap.add_argument("combos", nargs="*", help="KC_LSFT+KC_H+KC_A のように + でつないだ組み合わせ")
    ap.add_argument("--keymap", default="default", help="キーマップ名（Tijuana は vial）")
    ap.add_argument("--scan3", action="store_true", help="ゴーストが出る 3 キーの組み合わせを全列挙する")
    a = ap.parse_args()

    keymap, rows = load(a.keyboard, a.keymap)
    half = rows // 2
    cols = max(c for _, c in keymap) + 1
    inv = {}
    for p, k in sorted(keymap.items()):
        inv.setdefault(k, p)

    def name(p):
        return f"{keymap.get(p, '(未配置)')}{list(p)}"

    for combo in a.combos:
        try:
            pressed = {inv[k] for k in combo.split("+")}
        except KeyError as e:
            sys.exit(f"ベース層にないキーコード: {e}")
        ghosts = sorted(scan(pressed, half, cols) - pressed)
        print(f"{combo}: ゴースト -> {', '.join(map(name, ghosts)) if ghosts else 'なし'}")

    if a.scan3:
        n = 0
        for trio in itertools.combinations(sorted(keymap), 3):
            ghosts = sorted(scan(set(trio), half, cols) - set(trio))
            if ghosts:
                n += 1
                print(" + ".join(map(name, trio)), "->", ", ".join(map(name, ghosts)))
        print(f"ゴーストが出る 3 キーの組み合わせ: {n} 通り")


if __name__ == "__main__":
    main()
