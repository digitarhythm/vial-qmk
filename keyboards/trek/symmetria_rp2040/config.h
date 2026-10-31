/*
Copyright 2021 Salicylic_Acid
Copyright 2026 Hajime Oh-yake (@Hajime Oh-yake)

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 2 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
*/

#pragma once

/* key matrix size (pins are in keyboard.json; scanning is done by matrix.c) */
#define MATRIX_ROWS 8
#define MATRIX_COLS 7

//#define ENCODER_DIRECTION_FLIP
#define ENCODER_DEFAULT_POS 0x3

#define DEBOUNCE 50

#define TAPPING_TERM 200
#define HOLD_ON_OTHER_KEY_PRESS /* Vial's QMK Settings overrides this per key; keymap.c makes it default ON */
#define QUICK_TAP_TERM 0 /* QMK Settings overrides this too; keymap.c writes 0 on an EEPROM reset */
//#define RETRO_TAPPING

/* Vial: 6 layers (0-2 as trek/symmetria, 3-5 free); RP2040 emulates a large EEPROM, so 32 tap dance slots still fit */
#define DYNAMIC_KEYMAP_LAYER_COUNT 6
#define LAYER_STATE_8BIT
