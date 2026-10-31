#!/usr/bin/env python3
"""Acceptance tests for the Lagoon SP 48 tap dance slots change (docs/tapdance-48-spec.md, section 5).

Usage (from the vial-qmk root):
    python3 -I keyboards/trek/lagoonsp/tests/test_tapdance.py                     # static tests only
    LAGOONSP_BUILD=1 python3 -I keyboards/trek/lagoonsp/tests/test_tapdance.py    # + L5/L6 build tests
"""
import json
import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path

KB_DIR = Path(__file__).resolve().parents[1]
QMK_ROOT = KB_DIR.parents[2]
KM_DIR = KB_DIR / "keymaps" / "default"
OBJ_DIR = QMK_ROOT / ".build" / "obj_trek_lagoonsp_default"
ELF = QMK_ROOT / ".build" / "trek_lagoonsp_default.elf"

TAP_DANCE_ENTRIES = 48
HOST_OS_COUNT = 16
NORMAL_TAP_DANCE = 32


def read(path):
    return path.read_text(encoding="utf-8")


def strip_c_comments(src):
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"//[^\n]*", "", src)


def configured_entries():
    m = re.search(r"(?m)^\s*#define\s+VIAL_TAP_DANCE_ENTRIES\s+(\d+)\b", strip_c_comments(read(KM_DIR / "config.h")))
    return int(m.group(1)) if m else None


def host_os_count():
    return json.loads(read(KM_DIR / "vial.json"))["hostOS"]["count"]


class StaticTests(unittest.TestCase):
    def test_l1_tap_dance_entries(self):
        self.assertEqual(configured_entries(), TAP_DANCE_ENTRIES)

    def test_l2_host_os_count_unchanged(self):
        self.assertEqual(host_os_count(), HOST_OS_COUNT)

    def test_l3_normal_tap_dance_slots(self):
        entries = configured_entries()
        self.assertIsNotNone(entries, "VIAL_TAP_DANCE_ENTRIES is not set")
        self.assertEqual(entries - host_os_count(), NORMAL_TAP_DANCE)

    def test_l4_host_os_still_included(self):
        self.assertRegex(read(KM_DIR / "rules.mk"), r"(?m)^include quantum/host_os/host_os\.mk")


@unittest.skipUnless(os.environ.get("LAGOONSP_BUILD") == "1", "set LAGOONSP_BUILD=1 to run build tests")
class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = subprocess.run(
            ["qmk", "compile", "-kb", "trek/lagoonsp", "-km", "default"],
            cwd=QMK_ROOT, capture_output=True, text=True,
        )

    def test_l5_build_succeeds(self):
        self.assertEqual(self.result.returncode, 0, self.result.stdout[-3000:] + self.result.stderr[-3000:])

    def test_l6_slot_counts_in_firmware(self):
        self.assertEqual(self.result.returncode, 0, "build failed")
        # vial.c: static uint8_t dance_state[VIAL_TAP_DANCE_ENTRIES]
        nm = shutil.which("arm-none-eabi-nm")
        self.assertIsNotNone(nm, "arm-none-eabi-nm not found")
        out = subprocess.run([nm, "-S", str(ELF)], capture_output=True, text=True, check=True).stdout
        m = re.search(r"(?m)^[0-9a-f]+ ([0-9a-f]+) \w dance_state$", out)
        self.assertIsNotNone(m, "dance_state symbol not found")
        self.assertEqual(int(m.group(1), 16), TAP_DANCE_ENTRIES)
        # host_os.mk: OPT_DEFS += -DHOST_OS_COUNT=<count from vial.json>
        cflags = "".join(read(p) for p in OBJ_DIR.glob("cflags.txt"))
        self.assertIn(f"-DHOST_OS_COUNT={HOST_OS_COUNT}", cflags)


if __name__ == "__main__":
    unittest.main(verbosity=2)
