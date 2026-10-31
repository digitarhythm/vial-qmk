VIA_ENABLE = yes
VIAL_ENABLE = yes
VIALRGB_ENABLE = yes
RGBLIGHT_ENABLE = no
RGB_MATRIX_ENABLE = yes
LTO_ENABLE = yes
SPACE_CADET_ENABLE = no

# HostOS: the last N tap dance slots act as HostOS keys; N comes from "hostOS" in vial.json
# (see quantum/host_os/docs/host-os-guide.md)
include quantum/host_os/host_os.mk

# RP2040 has room for everything Vial enables by default: full QMK Settings, Combos,
# Key Overrides, Caps Word, Layer Lock and Repeat Key (the ATmega32u4 build turns these off).
