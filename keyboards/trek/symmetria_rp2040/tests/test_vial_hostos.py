#!/usr/bin/env python3
"""Acceptance tests for SYMMETRIA on an Adafruit KB2040 (RP2040) (docs/vial-hostos-spec.md, section 6).

Same layout, wiring and LEDs as trek/symmetria (ATmega32u4); the 32u4 feature cuts are undone.

Usage (from the vial-qmk root):
    python3 -I keyboards/trek/symmetria_rp2040/tests/test_vial_hostos.py                            # static tests only
    SYMMETRIA_RP2040_BUILD=1 python3 -I keyboards/trek/symmetria_rp2040/tests/test_vial_hostos.py   # + T7/T8 build tests
"""
import json
import os
import re
import subprocess
import unittest
from pathlib import Path

KB_DIR = Path(__file__).resolve().parents[1]
QMK_ROOT = KB_DIR.parents[2]
KM_DIR = KB_DIR / "keymaps" / "default"
AVR_DIR = KB_DIR.parent / "symmetria"  # the 32u4 build this port must stay in step with
AVR_KM_DIR = AVR_DIR / "keymaps" / "default"

# The 51 matrix positions of SYMMETRIA
EXPECTED_KEYS = (
    {(r, c) for r in (0, 1, 2, 4, 5, 6) for c in range(7)}
    | {(3, c) for c in (0, 2, 3, 4, 6)}
    | {(7, c) for c in (2, 3, 4, 6)}
)

# Spec section 2: Pro Micro pins of trek/symmetria translated with promicro_to_kb2040
EXPECTED_ROWS = ["GP2", "GP3", "GP4", "GP5"]                         # D1 D0 D4 C6
EXPECTED_COLS = ["GP29", "GP28", "GP27", "GP26", "GP18", "GP20", "GP19"]  # F4 F5 F6 F7 B1 B3 B2
EXPECTED_ENC = [("GP6", "GP7"), ("GP8", "GP9"), ("GP1", "GP10")]     # D7/E6 B4/B5 D2/B6
EXPECTED_LED_PIN = "GP0"                                              # D3

# Spec section 3: every effect the Vial lighting tab (VialRGB) can select; SOLID_COLOR is always built in.
# Read from Vial itself so a Vial update that adds one shows up here. (The 32u4 build had 4.)
VIALRGB_EFFECTS = sorted(
    set(re.findall(r"VIALRGB_EFFECT_(\w+)", (QMK_ROOT / "quantum" / "vialrgb_effects.inc").read_text(encoding="utf-8")))
    - {"OFF", "DIRECT", "SOLID_COLOR"}
)

# Spec section 4 (same as trek/symmetria): slot -> {field: keycode}; a missing field must be absent (empty)
EXPECTED_HOS = {
    0: {"kc_macos": "LGUI_T(KC_BSPC)", "kc_windows": "LCTL_T(KC_BSPC)", "kc_linux": "LCTL_T(KC_BSPC)", "kc_default": "LCTL_T(KC_BSPC)"},
    1: {"kc_macos": "RGUI_T(KC_ENT)", "kc_windows": "RCTL_T(KC_ENT)", "kc_linux": "RCTL_T(KC_ENT)", "kc_default": "RCTL_T(KC_ENT)"},
    2: {"kc_macos": "RCTL_T(KC_LNG1)", "kc_windows": "RGUI_T(KC_LNG1)", "kc_linux": "RGUI_T(KC_LNG1)", "kc_default": "RGUI_T(KC_LNG1)"},
    3: {"kc_windows": "LGUI(KC_G)"},
    4: {"kc_windows": "LGUI(KC_V)"},
    5: {"kc_macos": "LGUI(KC_LBRC)", "kc_windows": "KC_WBAK", "kc_linux": "KC_WBAK", "kc_default": "KC_WBAK"},
    6: {"kc_macos": "LGUI(KC_RBRC)", "kc_windows": "KC_WFWD", "kc_linux": "KC_WFWD", "kc_default": "KC_WFWD"},
}


def read(path):
    return path.read_text(encoding="utf-8")


def c_function(src, name):
    """Body of a top-level C function (from its name to the closing brace in column 0)."""
    m = re.search(r"^[\w ]*\b" + name + r"\s*\([^)]*\)\s*\{", src, re.M)
    if m is None:
        return None
    return src[m.start():src.index("\n}", m.end()) + 2]


def strip_c_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def kle_labels(keymap):
    """Yield the first-line label of every key in a KLE keymap."""
    for row in keymap:
        for item in row:
            if isinstance(item, str):
                yield item


def balanced(src, start):
    """Return the text between the '(' at src[start] and its matching ')'."""
    depth = 0
    for i in range(start, len(src)):
        if src[i] == "(":
            depth += 1
        elif src[i] == ")":
            depth -= 1
            if depth == 0:
                return src[start + 1:i]
    raise ValueError("unbalanced parentheses")


def layers(src):
    """{layer name: [keycodes]} of every [_NAME] = LAYOUT(...) in a keymap."""
    out = {}
    for m in re.finditer(r"\[(_\w+)\]\s*=\s*LAYOUT\(", src):
        body = balanced(src, m.end() - 1)
        cells, depth, cur = [], 0, ""
        for ch in body:
            depth += ch == "("
            depth -= ch == ")"
            if ch == "," and depth == 0:
                cells.append(cur.strip())
                cur = ""
            else:
                cur += ch
        cells.append(cur.strip())
        out[m.group(1)] = [re.sub(r"\s+", "", c) for c in cells]
    return out


def led_config(src):
    m = re.search(r"g_led_config\s*=\s*\{\{.*?\}\s*\}\s*;", src, flags=re.S)
    return re.sub(r"\s+", "", m.group(0)) if m else None


class StaticTests(unittest.TestCase):
    def test_t1_keyboard_json_hardware(self):
        self.assertFalse((KB_DIR / "info.json").exists())
        kb = json.loads(read(KB_DIR / "keyboard.json"))
        self.assertEqual(kb["processor"], "RP2040")
        self.assertEqual(kb["bootloader"], "rp2040")
        # Spec section 3: same VID/PID as trek/symmetria (same physical layout)
        avr = json.loads(read(AVR_DIR / "keyboard.json"))
        self.assertEqual(kb["usb"]["vid"].lower(), "0x1209")
        self.assertEqual(kb["usb"]["pid"].lower(), "0x516b")
        self.assertEqual(kb["usb"]["pid"].lower(), avr["usb"]["pid"].lower())
        self.assertEqual(kb["matrix_pins"]["rows"], EXPECTED_ROWS)
        self.assertEqual(kb["matrix_pins"]["cols"], EXPECTED_COLS)
        self.assertEqual(kb["ws2812"]["pin"], EXPECTED_LED_PIN)
        self.assertEqual(kb["ws2812"]["driver"], "vendor")
        self.assertEqual(kb["rgb_matrix"]["driver"], "ws2812")
        rotary = kb["encoder"]["rotary"]
        self.assertEqual([(e["pin_a"], e["pin_b"]) for e in rotary], EXPECTED_ENC)
        self.assertEqual([e["resolution"] for e in rotary],
                         [e["resolution"] for e in avr["encoder"]["rotary"]])
        self.assertTrue(kb["features"]["bootmagic"])
        self.assertTrue(kb["features"]["encoder"])

    def test_t2_keyboard_json_layout(self):
        kb = json.loads(read(KB_DIR / "keyboard.json"))
        layouts = list(kb["layouts"].values())
        self.assertEqual(len(layouts), 1)
        keys = [tuple(k["matrix"]) for k in layouts[0]["layout"]]
        self.assertEqual(len(keys), len(set(keys)), "duplicate matrix positions")
        self.assertEqual(set(keys), EXPECTED_KEYS)

    def test_t3_vial_json(self):
        vj = json.loads(read(KM_DIR / "vial.json"))
        self.assertEqual(vj["vendorId"].lower(), "0x1209")
        self.assertEqual(vj["productId"].lower(), "0x516b")
        self.assertEqual(vj["hostOS"], {"count": 16})
        self.assertEqual(vj["lighting"], "vialrgb")
        self.assertEqual(vj["matrix"], {"rows": 8, "cols": 7})
        keys, encoders = set(), set()
        for label in kle_labels(vj["layouts"]["keymap"]):
            parts = label.split("\n")
            a, b = (int(x) for x in parts[0].split(","))
            if len(parts) > 9 and parts[9] == "e":
                encoders.add((a, b))
            else:
                keys.add((a, b))
        self.assertEqual(keys, EXPECTED_KEYS)
        self.assertEqual(encoders, {(e, d) for e in range(3) for d in range(2)})

    def test_t4_keymap_rules(self):
        rules = read(KM_DIR / "rules.mk")
        for opt in ("VIA_ENABLE", "VIAL_ENABLE", "VIALRGB_ENABLE", "RGB_MATRIX_ENABLE"):
            self.assertRegex(rules, rf"(?m)^{opt}\s*=\s*yes", f"{opt} must be yes")
        self.assertRegex(rules, r"(?m)^include quantum/host_os/host_os\.mk")
        # The 32u4 cuts must be gone so Vial's defaults (all yes) apply
        for opt in ("QMK_SETTINGS", "KEY_OVERRIDE_ENABLE", "CAPS_WORD_ENABLE", "LAYER_LOCK_ENABLE",
                    "REPEAT_KEY_ENABLE", "COMBO_ENABLE", "TAP_DANCE_ENABLE"):
            self.assertNotRegex(rules, rf"(?m)^{opt}\s*=\s*no", f"{opt} must not be disabled")
        self.assertNotIn("qmk_settings_slim", rules)
        self.assertNotIn("-DQMK_SETTINGS", rules)

    def test_t5_keymap_layers(self):
        src = strip_c_comments(read(KM_DIR / "keymap.c"))
        avr = strip_c_comments(read(AVR_KM_DIR / "keymap.c"))
        self.assertIn('#include "host_os.h"', src)
        got, ref = layers(src), layers(avr)
        names = list(got)
        self.assertEqual(len(names), 6, "6 layers")
        self.assertEqual(names[:3], ["_BASE", "_RAISE", "_ADJUST"])
        for name in names[:3]:
            self.assertEqual(got[name], ref[name], f"{name} differs from trek/symmetria")
        for name in names[3:]:
            self.assertEqual(len(got[name]), 51)
            self.assertEqual(set(got[name]), {"_______"}, f"{name} must be all transparent")
        self.assertRegex(read(KB_DIR / "config.h"), r"#define DYNAMIC_KEYMAP_LAYER_COUNT 6\b")
        # encoder map: one entry per layer
        m = re.search(r"encoder_map\[\]\[NUM_ENCODERS\]\[NUM_DIRECTIONS\]\s*=\s*\{(.*?)\};", src, flags=re.S)
        self.assertIsNotNone(m)
        self.assertEqual(len(re.findall(r"\[_\w+\]\s*=", m.group(1))), 6)
        # HostOS defaults (same as trek/symmetria)
        for n in range(8):
            self.assertRegex(src, rf"\bHOS\({n}\)", f"HOS({n}) is not placed in the keymap")
        for n, fields in EXPECTED_HOS.items():
            m = re.search(rf"\[{n}\]\s*=\s*HOST_OS\(", src)
            self.assertIsNotNone(m, f"no default for HOS({n})")
            body = re.sub(r"\s+", "", balanced(src, m.end() - 1))
            got_f = {}
            for part in re.finditer(r"\.(kc_\w+)=", body):
                rest = body[part.end():]
                depth, end = 0, len(rest)
                for i, ch in enumerate(rest):
                    depth += ch == "("
                    depth -= ch == ")"
                    if ch == "," and depth == 0:
                        end = i
                        break
                got_f[part.group(1)] = rest[:end]
            self.assertEqual(got_f, fields, f"HOS({n}) defaults differ from the spec")

    def test_t6_vial_config(self):
        cfg = strip_c_comments(read(KM_DIR / "config.h"))
        # same UID as trek/symmetria (same physical layout)
        self.assertRegex(cfg, r"#define VIAL_KEYBOARD_UID \{0x37, 0xD3, 0x35, 0xC7, 0x90, 0xF0, 0xC9, 0xD1\}")
        self.assertRegex(cfg, r"#define VIAL_UNLOCK_COMBO_ROWS \{\s*0,\s*1\s*\}")
        self.assertRegex(cfg, r"#define VIAL_UNLOCK_COMBO_COLS \{\s*0,\s*0\s*\}")
        self.assertRegex(cfg, r"#define VIAL_TAP_DANCE_ENTRIES 32\b")
        self.assertNotIn("VIAL_COMBO_ENTRIES", cfg)
        self.assertRegex(cfg, r"#define RGB_MATRIX_LED_COUNT 48\b")
        self.assertRegex(cfg, r"#define RGB_MATRIX_MAXIMUM_BRIGHTNESS 200\b")
        self.assertRegex(cfg, r"#define RGB_MATRIX_KEYPRESSES\b")
        effects = sorted(re.findall(r"#define ENABLE_RGB_MATRIX_(\w+)", cfg))
        self.assertEqual(len(VIALRGB_EFFECTS), 42)
        self.assertEqual(effects, VIALRGB_EFFECTS)

    def test_t9_tap_hold_defaults(self):
        """Spec section 3.1: after an EEPROM reset Hold on other key press is ON and Quick tap term is 0."""
        src = strip_c_comments(read(KM_DIR / "keymap.c"))
        m = re.search(r"void\s+eeconfig_init_user\s*\(\s*void\s*\)\s*\{", src)
        self.assertIsNotNone(m, "eeconfig_init_user() missing")
        body = src[m.end():src.index("\n}", m.end())]
        self.assertRegex(body, r"qmk_settings_set\(\s*23\s*,")
        self.assertRegex(body, r"qmk_settings_set\(\s*25\s*,")
        self.assertRegex(body, r"uint8_t\s+\w+\s*=\s*1\s*;")
        self.assertRegex(body, r"uint16_t\s+\w+\s*=\s*0\s*;")

    def test_t10_led_map(self):
        """48 per-key LEDs, identical to trek/symmetria."""
        src = strip_c_comments(read(KM_DIR / "keymap.c"))
        avr = strip_c_comments(read(AVR_KM_DIR / "keymap.c"))
        self.assertIsNotNone(led_config(src), "g_led_config missing")
        self.assertEqual(led_config(src), led_config(avr))

    def test_t11_files(self):
        """Spec section 5: no 32u4 leftovers; the scanner is trek/symmetria's plus the duplex anti-ghost filter."""
        self.assertFalse((KM_DIR / "qmk_settings_slim.c").exists(), "conflicts with Vial's full QMK Settings")
        self.assertEqual(list(KB_DIR.glob("*.hex*")), [], "32u4 firmware must not ship with the KB2040 port")
        src = strip_c_comments(read(KB_DIR / "matrix.c"))
        avr = strip_c_comments(read(AVR_DIR / "matrix.c"))
        # the per-direction readers are unchanged from trek/symmetria
        for fn in ("read_cols_on_row", "read_rows_on_col", "select_row", "unselect_row", "select_col", "unselect_col"):
            self.assertEqual(c_function(src, fn), c_function(avr, fn), f"{fn}() differs from trek/symmetria")
        # anti-ghost (keyboards/trek/docs/duplex-antighost-spec.md)
        self.assertIn('#include "duplex_antighost.h"', src)
        self.assertRegex(src, r"static\s+matrix_row_t\s+raw_scan\[MATRIX_ROWS\]\s*;")
        self.assertRegex(c_function(src, "matrix_init_custom"), r"duplex_antighost_init\(\s*&antighost\s*\)")
        scan = c_function(src, "matrix_scan_custom")
        self.assertRegex(scan, r"read_cols_on_row\(\s*raw_scan\s*,")
        self.assertRegex(scan, r"read_rows_on_col\(\s*raw_scan\s*,")
        self.assertRegex(scan, r"return\s+duplex_antighost_filter\(\s*&antighost\s*,\s*raw_scan\s*,\s*current_matrix\s*,"
                               r"\s*MATRIX_ROWS\s*/\s*2\s*,\s*MATRIX_COLS\s*\)\s*;")
        # only the 4 real row pins are touched (row_pins[4..7] are 0 = GP0, the LED pin)
        self.assertNotRegex(src, r"x\s*<\s*MATRIX_ROWS\s*;")
        self.assertRegex(read(KB_DIR / "rules.mk"), r"(?m)^SRC\s*\+=\s*duplex_antighost\.c\b")


@unittest.skipUnless(os.environ.get("SYMMETRIA_RP2040_BUILD") == "1", "set SYMMETRIA_RP2040_BUILD=1 to run build tests")
class BuildTests(unittest.TestCase):
    UF2 = QMK_ROOT / "trek_symmetria_rp2040_default.uf2"

    @classmethod
    def setUpClass(cls):
        cls.before = cls.UF2.stat().st_mtime if cls.UF2.exists() else 0
        cls.result = subprocess.run(
            ["qmk", "compile", "-kb", "trek/symmetria_rp2040", "-km", "default"],
            cwd=QMK_ROOT, capture_output=True, text=True,
        )

    def test_t7_build_succeeds(self):
        self.assertEqual(self.result.returncode, 0, self.result.stdout[-3000:] + self.result.stderr[-3000:])

    def test_t8_uf2_generated(self):
        self.assertEqual(self.result.returncode, 0, "build failed")
        self.assertTrue(self.UF2.exists())
        self.assertGreater(self.UF2.stat().st_mtime, self.before, "uf2 was not rebuilt")
        print(f"\nuf2: {self.UF2.stat().st_size} bytes")


if __name__ == "__main__":
    unittest.main(verbosity=2)
