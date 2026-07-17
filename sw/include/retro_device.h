#ifndef RETRO_DEVICE_H
#define RETRO_DEVICE_H

#include <stdbool.h>
#include <stdint.h>

#include "retro_config.h"
#include "retro_mmio.h"

enum {
    RETRO_OK = 0,
    RETRO_ERR_ARGUMENT = -1,
    RETRO_ERR_IO = -2,
    RETRO_ERR_IDENTITY = -3,
    RETRO_ERR_RANGE = -4,
    RETRO_ERR_TIMEOUT = -5,
    RETRO_ERR_UNSUPPORTED = -6
};

typedef struct retro_device {
    retro_mmio_t *mmio;
} retro_device_t;

typedef struct retro_status {
    uint32_t core_id;
    uint32_t version;
    uint32_t capabilities;
    uint32_t input_width;
    uint32_t input_height;
    uint32_t video_status;
    uint32_t pending_version;
    uint32_t active_version;
    uint32_t frame_count;
    uint32_t line_count;
    uint32_t pixel_count;
    uint32_t protocol_errors;
    uint32_t saturation_count;
    uint32_t commit_count;
} retro_status_t;

int retro_device_init(retro_device_t *device, retro_mmio_t *mmio, bool validate_identity);
int retro_device_read(retro_device_t *device, uint32_t offset, uint32_t *value);
int retro_device_status(retro_device_t *device, retro_status_t *status);
int retro_device_get_config(retro_device_t *device, retro_config_t *config);
int retro_device_configure(retro_device_t *device, const retro_config_t *config,
                           uint32_t *pending_version);
int retro_device_bypass(retro_device_t *device, bool enabled, uint32_t *pending_version);
int retro_device_soft_reset(retro_device_t *device);
int retro_device_set_named(retro_device_t *device, const char *name, int64_t value,
                           uint32_t *pending_version);
int retro_device_effect_set(retro_device_t *device, const char *effect, const char *parameter,
                            int64_t value, uint32_t *pending_version);
int retro_device_commit(retro_device_t *device, bool wait, unsigned timeout_ms,
                        uint32_t *version);
const char *retro_error_string(int status);

#endif /* RETRO_DEVICE_H */
