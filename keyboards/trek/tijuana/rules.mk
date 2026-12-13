MAGIC_ENABLE = no

AUDIO_ENABLE = no
GRAVE_ESC_ENABLE = yes
SPACE_CADET_ENABLE = no
ENCODER_ENABLE = yes

CUSTOM_MATRIX = lite
DEBOUNCE_TYPE = sym_eager_pk

SRC += matrix.c
SRC += duplex_antighost.c  # keyboards/trek/ (アンチゴースト)
