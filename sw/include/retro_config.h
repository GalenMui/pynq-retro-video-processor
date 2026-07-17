#ifndef RETRO_CONFIG_H
#define RETRO_CONFIG_H

#include <stdbool.h>
#include <stdint.h>

typedef struct retro_config {
    bool global_enable;
    bool global_bypass;
    bool fir_enable;
    int16_t luma_side;
    int16_t luma_center;
    int16_t chroma_side;
    int16_t chroma_center;
    bool delay_enable;
    int8_t chroma_delay;
    bool color_enable;
    int16_t luma_offset;
    uint8_t saturation_q1_7;
} retro_config_t;

#endif /* RETRO_CONFIG_H */
