/* Generated from the YAML files in config/presets. Do not edit. */
#include "retro_presets.h"

#include <string.h>

static const retro_named_preset_t presets[] = {
    {
        .name = "clean_digital",
        .description = "Bit-exact RGB sidecar selected; every effect disabled.",
        .config = {
            .global_enable = true,
            .global_bypass = true,
            .fir_enable = false,
            .luma_side = 0,
            .luma_center = 256,
            .chroma_side = 0,
            .chroma_center = 256,
            .delay_enable = false,
            .chroma_delay = 0,
            .color_enable = false,
            .luma_offset = 0,
            .saturation_q1_7 = 128u,
        },
    },
    {
        .name = "clean_pvm",
        .description = "Milestone 1 approximation using a crisp signal path; scanlines and aperture grille remain planned.",
        .config = {
            .global_enable = true,
            .global_bypass = false,
            .fir_enable = true,
            .luma_side = -12,
            .luma_center = 280,
            .chroma_side = 16,
            .chroma_center = 224,
            .delay_enable = false,
            .chroma_delay = 0,
            .color_enable = true,
            .luma_offset = -2,
            .saturation_q1_7 = 136u,
        },
    },
    {
        .name = "composite_anime",
        .description = "Mild causal luma softness, stronger chroma softness, one-pixel chroma lag, and restrained saturation.",
        .config = {
            .global_enable = true,
            .global_bypass = false,
            .fir_enable = true,
            .luma_side = 24,
            .luma_center = 208,
            .chroma_side = 64,
            .chroma_center = 128,
            .delay_enable = true,
            .chroma_delay = 1,
            .color_enable = true,
            .luma_offset = 0,
            .saturation_q1_7 = 120u,
        },
    },
    {
        .name = "vhs_fansub_preview",
        .description = "Uses only Milestone 1 blocks; temporal tracking, dropouts, head switching, and ghosting are not implemented.",
        .config = {
            .global_enable = true,
            .global_bypass = false,
            .fir_enable = true,
            .luma_side = 40,
            .luma_center = 176,
            .chroma_side = 80,
            .chroma_center = 96,
            .delay_enable = true,
            .chroma_delay = 2,
            .color_enable = true,
            .luma_offset = 6,
            .saturation_q1_7 = 104u,
        },
    },
};

size_t retro_preset_count(void)
{
    return sizeof(presets) / sizeof(presets[0]);
}

const retro_named_preset_t *retro_preset_at(size_t index)
{
    return index < retro_preset_count() ? &presets[index] : NULL;
}

const retro_named_preset_t *retro_preset_find(const char *name)
{
    size_t index;
    if (name == NULL) {
        return NULL;
    }
    for (index = 0; index < retro_preset_count(); ++index) {
        if (strcmp(name, presets[index].name) == 0) {
            return &presets[index];
        }
    }
    return NULL;
}
