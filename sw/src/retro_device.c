#include "retro_device.h"

#include "retro_video_regs.h"

#include <limits.h>
#include <stddef.h>
#include <string.h>
#include <time.h>

typedef struct named_register {
    const char *name;
    uint32_t offset;
    unsigned width;
    bool is_signed;
    int64_t minimum;
    int64_t maximum;
} named_register_t;

static const named_register_t writable_registers[] = {
    {"GLOBAL_CONTROL", RETRO_REG_GLOBAL_CONTROL, 32u, false, 0, UINT32_MAX},
    {"MODULE_ENABLE", RETRO_REG_MODULE_ENABLE, 32u, false, 0, UINT32_MAX},
    {"PENDING_VERSION", RETRO_REG_PENDING_VERSION, 32u, false, 0, UINT32_MAX},
    {"LUMA_FIR_SIDE", RETRO_REG_LUMA_FIR_SIDE, 10u, true, -512, 511},
    {"LUMA_FIR_CENTER", RETRO_REG_LUMA_FIR_CENTER, 10u, true, -512, 511},
    {"CHROMA_FIR_SIDE", RETRO_REG_CHROMA_FIR_SIDE, 10u, true, -512, 511},
    {"CHROMA_FIR_CENTER", RETRO_REG_CHROMA_FIR_CENTER, 10u, true, -512, 511},
    {"CHROMA_DELAY", RETRO_REG_CHROMA_DELAY, 3u, true, -2, 2},
    {"LUMA_OFFSET", RETRO_REG_LUMA_OFFSET, 9u, true, -128, 127},
    {"SATURATION_Q1_7", RETRO_REG_SATURATION_Q1_7, 8u, false, 0, 255},
};

static int read_register(retro_device_t *device, uint32_t offset, uint32_t *value)
{
    if (device == NULL || device->mmio == NULL || value == NULL) {
        return RETRO_ERR_ARGUMENT;
    }
    return retro_mmio_read32(device->mmio, offset, value) == 0 ? RETRO_OK : RETRO_ERR_IO;
}

static int write_register(retro_device_t *device, uint32_t offset, uint32_t value)
{
    if (device == NULL || device->mmio == NULL) {
        return RETRO_ERR_ARGUMENT;
    }
    return retro_mmio_write32(device->mmio, offset, value) == 0 ? RETRO_OK : RETRO_ERR_IO;
}

static int decode_signed(uint32_t value, unsigned width)
{
    uint32_t mask = (UINT32_C(1) << width) - 1u;
    uint32_t sign = UINT32_C(1) << (width - 1u);
    value &= mask;
    return (value & sign) != 0u ? (int)(value - (UINT32_C(1) << width)) : (int)value;
}

static uint32_t encode_signed(int64_t value, unsigned width)
{
    return (uint32_t)value & ((UINT32_C(1) << width) - 1u);
}

static int validate_config(const retro_config_t *config)
{
    if (config == NULL) {
        return RETRO_ERR_ARGUMENT;
    }
    if (config->luma_side < -512 || config->luma_side > 511 ||
        config->luma_center < -512 || config->luma_center > 511 ||
        config->chroma_side < -512 || config->chroma_side > 511 ||
        config->chroma_center < -512 || config->chroma_center > 511 ||
        config->chroma_delay < -2 || config->chroma_delay > 2 ||
        config->luma_offset < -128 || config->luma_offset > 127) {
        return RETRO_ERR_RANGE;
    }
    return RETRO_OK;
}

static int ensure_pending_version(retro_device_t *device, uint32_t *version)
{
    uint32_t active;
    uint32_t pending;
    int status = read_register(device, RETRO_REG_ACTIVE_VERSION, &active);
    if (status != RETRO_OK) {
        return status;
    }
    status = read_register(device, RETRO_REG_PENDING_VERSION, &pending);
    if (status != RETRO_OK) {
        return status;
    }
    if (pending == active) {
        pending = active + 1u;
        status = write_register(device, RETRO_REG_PENDING_VERSION, pending);
        if (status != RETRO_OK) {
            return status;
        }
    }
    if (version != NULL) {
        *version = pending;
    }
    return RETRO_OK;
}

int retro_device_init(retro_device_t *device, retro_mmio_t *mmio, bool validate_identity)
{
    uint32_t core_id;
    int status;
    if (device == NULL || mmio == NULL) {
        return RETRO_ERR_ARGUMENT;
    }
    device->mmio = mmio;
    if (!validate_identity) {
        return RETRO_OK;
    }
    status = read_register(device, RETRO_REG_CORE_ID, &core_id);
    if (status != RETRO_OK) {
        return status;
    }
    return core_id == RETRO_CORE_ID ? RETRO_OK : RETRO_ERR_IDENTITY;
}

int retro_device_read(retro_device_t *device, uint32_t offset, uint32_t *value)
{
    return read_register(device, offset, value);
}

int retro_device_status(retro_device_t *device, retro_status_t *status)
{
    int result;
#define READ_STATUS(member, reg)                                                                  \
    do {                                                                                           \
        result = read_register(device, (reg), &status->member);                                   \
        if (result != RETRO_OK) {                                                                 \
            return result;                                                                         \
        }                                                                                          \
    } while (0)
    if (status == NULL) {
        return RETRO_ERR_ARGUMENT;
    }
    READ_STATUS(core_id, RETRO_REG_CORE_ID);
    READ_STATUS(version, RETRO_REG_VERSION);
    READ_STATUS(capabilities, RETRO_REG_CAPABILITIES);
    READ_STATUS(input_width, RETRO_REG_INPUT_WIDTH);
    READ_STATUS(input_height, RETRO_REG_INPUT_HEIGHT);
    READ_STATUS(video_status, RETRO_REG_VIDEO_STATUS);
    READ_STATUS(pending_version, RETRO_REG_PENDING_VERSION);
    READ_STATUS(active_version, RETRO_REG_ACTIVE_VERSION);
    READ_STATUS(frame_count, RETRO_REG_FRAME_COUNT);
    READ_STATUS(line_count, RETRO_REG_LINE_COUNT);
    READ_STATUS(pixel_count, RETRO_REG_PIXEL_COUNT);
    READ_STATUS(protocol_errors, RETRO_REG_PROTOCOL_ERRORS);
    READ_STATUS(saturation_count, RETRO_REG_SATURATION_COUNT);
    READ_STATUS(commit_count, RETRO_REG_COMMIT_COUNT);
#undef READ_STATUS
    return RETRO_OK;
}

int retro_device_get_config(retro_device_t *device, retro_config_t *config)
{
    uint32_t global_control;
    uint32_t module_enable;
    uint32_t value;
    int status;
    if (config == NULL) {
        return RETRO_ERR_ARGUMENT;
    }
    status = read_register(device, RETRO_REG_GLOBAL_CONTROL, &global_control);
    if (status != RETRO_OK) {
        return status;
    }
    status = read_register(device, RETRO_REG_MODULE_ENABLE, &module_enable);
    if (status != RETRO_OK) {
        return status;
    }
    config->global_enable = (global_control & RETRO_GLOBAL_CONTROL_ENABLE_MASK) != 0u;
    config->global_bypass = (global_control & RETRO_GLOBAL_CONTROL_BYPASS_MASK) != 0u;
    config->color_enable = (module_enable & RETRO_MODULE_ENABLE_COLOR_MASK) != 0u;
    config->fir_enable = (module_enable & RETRO_MODULE_ENABLE_FIR_MASK) != 0u;
    config->delay_enable = (module_enable & RETRO_MODULE_ENABLE_CHROMA_DELAY_MASK) != 0u;
#define READ_SIGNED(member, reg, bits)                                                             \
    do {                                                                                           \
        status = read_register(device, (reg), &value);                                             \
        if (status != RETRO_OK) {                                                                 \
            return status;                                                                         \
        }                                                                                          \
        config->member = decode_signed(value, (bits));                                             \
    } while (0)
    READ_SIGNED(luma_side, RETRO_REG_LUMA_FIR_SIDE, 10u);
    READ_SIGNED(luma_center, RETRO_REG_LUMA_FIR_CENTER, 10u);
    READ_SIGNED(chroma_side, RETRO_REG_CHROMA_FIR_SIDE, 10u);
    READ_SIGNED(chroma_center, RETRO_REG_CHROMA_FIR_CENTER, 10u);
    READ_SIGNED(chroma_delay, RETRO_REG_CHROMA_DELAY, 3u);
    READ_SIGNED(luma_offset, RETRO_REG_LUMA_OFFSET, 9u);
#undef READ_SIGNED
    status = read_register(device, RETRO_REG_SATURATION_Q1_7, &value);
    if (status != RETRO_OK) {
        return status;
    }
    config->saturation_q1_7 = (uint8_t)(value & 0xffu);
    return validate_config(config);
}

int retro_device_configure(retro_device_t *device, const retro_config_t *config,
                           uint32_t *pending_version)
{
    uint32_t global_control = 0u;
    uint32_t module_enable = 0u;
    int status = validate_config(config);
    if (status != RETRO_OK) {
        return status;
    }
    if (config->global_enable) {
        global_control |= RETRO_GLOBAL_CONTROL_ENABLE_MASK;
    }
    if (config->global_bypass) {
        global_control |= RETRO_GLOBAL_CONTROL_BYPASS_MASK;
    }
    if (config->color_enable) {
        module_enable |= RETRO_MODULE_ENABLE_COLOR_MASK;
    }
    if (config->fir_enable) {
        module_enable |= RETRO_MODULE_ENABLE_FIR_MASK;
    }
    if (config->delay_enable) {
        module_enable |= RETRO_MODULE_ENABLE_CHROMA_DELAY_MASK;
    }
#define WRITE_CONFIG(reg, value)                                                                  \
    do {                                                                                           \
        status = write_register(device, (reg), (value));                                           \
        if (status != RETRO_OK) {                                                                 \
            return status;                                                                         \
        }                                                                                          \
    } while (0)
    WRITE_CONFIG(RETRO_REG_GLOBAL_CONTROL, global_control);
    WRITE_CONFIG(RETRO_REG_MODULE_ENABLE, module_enable);
    WRITE_CONFIG(RETRO_REG_LUMA_FIR_SIDE, encode_signed(config->luma_side, 10u));
    WRITE_CONFIG(RETRO_REG_LUMA_FIR_CENTER, encode_signed(config->luma_center, 10u));
    WRITE_CONFIG(RETRO_REG_CHROMA_FIR_SIDE, encode_signed(config->chroma_side, 10u));
    WRITE_CONFIG(RETRO_REG_CHROMA_FIR_CENTER, encode_signed(config->chroma_center, 10u));
    WRITE_CONFIG(RETRO_REG_CHROMA_DELAY, encode_signed(config->chroma_delay, 3u));
    WRITE_CONFIG(RETRO_REG_LUMA_OFFSET, encode_signed(config->luma_offset, 9u));
    WRITE_CONFIG(RETRO_REG_SATURATION_Q1_7, config->saturation_q1_7);
#undef WRITE_CONFIG
    return ensure_pending_version(device, pending_version);
}

int retro_device_bypass(retro_device_t *device, bool enabled, uint32_t *pending_version)
{
    retro_config_t config;
    int status = retro_device_get_config(device, &config);
    if (status != RETRO_OK) {
        return status;
    }
    config.global_bypass = enabled;
    return retro_device_configure(device, &config, pending_version);
}

int retro_device_soft_reset(retro_device_t *device)
{
    return write_register(device, RETRO_REG_SOFT_RESET, RETRO_SOFT_RESET_REQUEST_MASK);
}

int retro_device_set_named(retro_device_t *device, const char *name, int64_t value,
                           uint32_t *pending_version)
{
    size_t index;
    uint32_t encoded;
    int status;
    if (name == NULL) {
        return RETRO_ERR_ARGUMENT;
    }
    for (index = 0; index < sizeof(writable_registers) / sizeof(writable_registers[0]); ++index) {
        const named_register_t *reg = &writable_registers[index];
        if (strcmp(name, reg->name) != 0) {
            continue;
        }
        if (value < reg->minimum || value > reg->maximum) {
            return RETRO_ERR_RANGE;
        }
        encoded = reg->is_signed ? encode_signed(value, reg->width) : (uint32_t)value;
        status = write_register(device, reg->offset, encoded);
        if (status != RETRO_OK) {
            return status;
        }
        return ensure_pending_version(device, pending_version);
    }
    return RETRO_ERR_UNSUPPORTED;
}

int retro_device_effect_set(retro_device_t *device, const char *effect, const char *parameter,
                            int64_t value, uint32_t *pending_version)
{
    retro_config_t config;
    int status;
    if (effect == NULL || parameter == NULL) {
        return RETRO_ERR_ARGUMENT;
    }
    status = retro_device_get_config(device, &config);
    if (status != RETRO_OK) {
        return status;
    }
    if (strcmp(effect, "chroma_blur") == 0) {
        if (strcmp(parameter, "enable") == 0) {
            config.fir_enable = value != 0;
        } else if (strcmp(parameter, "strength") == 0) {
            if (value < 0 || value > 127) {
                return RETRO_ERR_RANGE;
            }
            config.chroma_side = (int16_t)value;
            config.chroma_center = (int16_t)(256 - 2 * value);
        } else {
            return RETRO_ERR_UNSUPPORTED;
        }
    } else if (strcmp(effect, "chroma_delay") == 0) {
        if (strcmp(parameter, "enable") == 0) {
            config.delay_enable = value != 0;
        } else if (strcmp(parameter, "pixels") == 0) {
            config.chroma_delay = (int8_t)value;
        } else {
            return RETRO_ERR_UNSUPPORTED;
        }
    } else if (strcmp(effect, "color") == 0) {
        if (strcmp(parameter, "enable") == 0) {
            config.color_enable = value != 0;
        } else if (strcmp(parameter, "luma_offset") == 0) {
            config.luma_offset = (int16_t)value;
        } else if (strcmp(parameter, "saturation_q1_7") == 0) {
            if (value < 0 || value > 255) {
                return RETRO_ERR_RANGE;
            }
            config.saturation_q1_7 = (uint8_t)value;
        } else {
            return RETRO_ERR_UNSUPPORTED;
        }
    } else if (strcmp(effect, "fir") == 0) {
        if (strcmp(parameter, "enable") == 0) {
            config.fir_enable = value != 0;
        } else {
            return retro_device_set_named(device, parameter, value, pending_version);
        }
    } else {
        return RETRO_ERR_UNSUPPORTED;
    }
    return retro_device_configure(device, &config, pending_version);
}

static uint64_t monotonic_milliseconds(void)
{
    struct timespec time_value;
    if (clock_gettime(CLOCK_MONOTONIC, &time_value) != 0) {
        return 0u;
    }
    return (uint64_t)time_value.tv_sec * 1000u + (uint64_t)time_value.tv_nsec / 1000000u;
}

int retro_device_commit(retro_device_t *device, bool wait, unsigned timeout_ms, uint32_t *version)
{
    uint32_t target;
    uint32_t active;
    uint32_t video_status;
    uint64_t deadline;
    struct timespec pause = {.tv_sec = 0, .tv_nsec = 1000000};
    int status = ensure_pending_version(device, &target);
    if (status != RETRO_OK) {
        return status;
    }
    status = write_register(device, RETRO_REG_COMMIT, RETRO_COMMIT_REQUEST_MASK);
    if (status != RETRO_OK) {
        return status;
    }
    if (!wait) {
        if (version != NULL) {
            *version = target;
        }
        return RETRO_OK;
    }
    deadline = monotonic_milliseconds() + timeout_ms;
    do {
        status = read_register(device, RETRO_REG_ACTIVE_VERSION, &active);
        if (status != RETRO_OK) {
            return status;
        }
        status = read_register(device, RETRO_REG_VIDEO_STATUS, &video_status);
        if (status != RETRO_OK) {
            return status;
        }
        if (active == target && (video_status & RETRO_VIDEO_STATUS_COMMIT_PENDING_MASK) == 0u) {
            if (version != NULL) {
                *version = active;
            }
            return RETRO_OK;
        }
        (void)nanosleep(&pause, NULL);
    } while (monotonic_milliseconds() <= deadline);
    return RETRO_ERR_TIMEOUT;
}

const char *retro_error_string(int status)
{
    switch (status) {
    case RETRO_OK:
        return "success";
    case RETRO_ERR_ARGUMENT:
        return "invalid argument";
    case RETRO_ERR_IO:
        return "MMIO operation failed";
    case RETRO_ERR_IDENTITY:
        return "unexpected core identity";
    case RETRO_ERR_RANGE:
        return "value outside the documented register range";
    case RETRO_ERR_TIMEOUT:
        return "frame-boundary commit timed out";
    case RETRO_ERR_UNSUPPORTED:
        return "unsupported register, effect, or parameter";
    default:
        return "unknown error";
    }
}
