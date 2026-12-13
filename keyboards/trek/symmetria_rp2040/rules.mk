# Build Options (feature switches live in keyboard.json)
MAGIC_ENABLE = no
GRAVE_ESC_ENABLE = yes
ENCODER_MAP_ENABLE = yes

AUDIO_ENABLE = no
BACKLIGHT_ENABLE = no

CUSTOM_MATRIX = lite
DEBOUNCE_TYPE = sym_eager_pk

SRC += matrix.c
SRC += duplex_antighost.c  # keyboards/trek/ (アンチゴースト)
