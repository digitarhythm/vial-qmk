ENCODER_MAP_ENABLE = yes
MAGIC_ENABLE = no

BOOTMAGIC_ENABLE = yes
OS_DETECTION_ENABLE = yes
KEY_OVERRIDE_ENABLE = yes

AUDIO_ENABLE = no

CUSTOM_MATRIX = lite
DEBOUNCE_TYPE = sym_eager_pk

SRC += matrix.c
SRC += duplex_antighost.c  # keyboards/trek/ (アンチゴースト)
