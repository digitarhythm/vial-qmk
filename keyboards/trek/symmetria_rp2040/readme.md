# TReK Symmetria (KB2040)

[TReK Symmetria](../symmetria/) with an Adafruit **KB2040** (RP2040, Pro Micro compatible) instead of a Pro Micro.
Same PCB, layout, matrix, encoders and 48 per-key LEDs (WS2812, RGB Matrix); same USB VID/PID and Vial UID.
Because the RP2040 has 2 MB of flash, the features the ATmega32u4 build had to drop are back.

* Keyboard Maintainer: [digitarhythm](https://github.com/digitarhythm)
* Hardware Supported: TReK Symmetria PCB + Adafruit KB2040
* Hardware Availability: https://digitalforhumanlife.blogspot.com/

Make example for this keyboard (after setting up your build environment):

    make trek/symmetria_rp2040:default

## Pins (Pro Micro → KB2040)

| Use | Pro Micro | KB2040 silk | RP2040 |
|---|---|---|---|
| rows 0-3 | D1 D0 D4 C6 | 2 3 4 5 | GP2 GP3 GP4 GP5 |
| cols 0-3 | F4 F5 F6 F7 | A3 A2 A1 A0 | GP29 GP28 GP27 GP26 |
| cols 4-6 | B1 B3 B2 | CLK MI MO | GP18 GP20 GP19 |
| encoders | D7/E6, B4/B5, D2/B6 | 6/7, 8/9, RX/10 | GP6/GP7, GP8/GP9, GP1/GP10 |
| WS2812 | D3 | TX | GP0 (PIO driver) |

## Firmware

Keymap `default` is a **Vial** firmware with **HostOS** (16 entries, `HOS(0)`–`HOS(15)`).

| | ATmega32u4 Symmetria | KB2040 (this) |
|---|---|---|
| Layers | 3 | 6 (0-2 identical, 3-5 transparent) |
| Tap dance | 32 (16 HostOS + 16) | same |
| QMK Settings | 4 settings (`qmk_settings_slim.c`) | Vial's full tab |
| Key Override / Caps Word / Layer Lock / Repeat Key | off | on |
| Combos | 4 | Vial default |
| RGB Matrix effects | 4 | 42 (all the Vial lighting tab can select) |
| Vial lighting tab | no | yes (VialRGB) |
| Bootmagic | no | yes |

Tap-hold defaults match the 32u4 build: after an EEPROM reset `eeconfig_init_user()` turns
**Hold on other key press** ON and sets **Quick tap term** to 0. (The "Reset" button of Vial's
QMK Settings tab goes back to Vial's own defaults, Hold on other key press OFF.)

Vial unlock combo: hold `ESC` + `TAB`.

* [trek_symmetria_rp2040_default.uf2](trek_symmetria_rp2040_default.uf2) — keymap `default`

Spec and tests: `docs/vial-hostos-spec.md`, `tests/test_vial_hostos.py`.

## Bootloader

* Hold the KB2040's BOOT button while plugging in, then copy the `.uf2` onto the `RPI-RP2` drive
* Bootmagic: hold `ESC` (top-left, matrix [0,0]) while plugging in (this also clears the EEPROM)
* `QK_BOOT` from the keymap
