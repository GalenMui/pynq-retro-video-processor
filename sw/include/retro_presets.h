#ifndef RETRO_PRESETS_H
#define RETRO_PRESETS_H

#include <stddef.h>

#include "retro_config.h"

typedef struct retro_named_preset {
    const char *name;
    const char *description;
    retro_config_t config;
} retro_named_preset_t;

size_t retro_preset_count(void);
const retro_named_preset_t *retro_preset_at(size_t index);
const retro_named_preset_t *retro_preset_find(const char *name);

#endif /* RETRO_PRESETS_H */
