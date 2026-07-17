#include "retro_device.h"
#include "retro_presets.h"
#include "retro_video_regs.h"

#include <errno.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum {
    EXIT_USAGE_ERROR = 2,
    EXIT_MMIO_ERROR = 3,
    EXIT_IDENTITY_ERROR = 4,
    EXIT_OPERATION_ERROR = 5
};

typedef struct options {
    const char *backend;
    const char *device;
    uint64_t base;
    size_t span;
    bool json;
    int command_index;
} options_t;

static void usage(FILE *stream)
{
    fprintf(stream,
            "usage: retroctl [--backend mock|devmem] [--base ADDRESS] [--span BYTES] "
            "[--json] COMMAND\n"
            "commands:\n"
            "  status\n"
            "  reset\n"
            "  bypass on|off\n"
            "  set REGISTER VALUE\n"
            "  commit\n"
            "  preset list\n"
            "  preset load NAME\n"
            "  effect list\n"
            "  effect set NAME PARAMETER VALUE\n"
            "  monitor [COUNT]\n");
}

static int parse_u64(const char *text, uint64_t *value)
{
    char *end = NULL;
    unsigned long long parsed;
    if (text == NULL || value == NULL || text[0] == '-') {
        return -1;
    }
    errno = 0;
    parsed = strtoull(text, &end, 0);
    if (errno != 0 || end == text || *end != '\0') {
        return -1;
    }
    *value = (uint64_t)parsed;
    return 0;
}

static int parse_i64(const char *text, int64_t *value)
{
    char *end = NULL;
    long long parsed;
    if (text == NULL || value == NULL) {
        return -1;
    }
    errno = 0;
    parsed = strtoll(text, &end, 0);
    if (errno != 0 || end == text || *end != '\0') {
        return -1;
    }
    *value = (int64_t)parsed;
    return 0;
}

static int parse_bool(const char *text, bool *value)
{
    if (text == NULL || value == NULL) {
        return -1;
    }
    if (strcmp(text, "on") == 0 || strcmp(text, "true") == 0 || strcmp(text, "1") == 0 ||
        strcmp(text, "enable") == 0 || strcmp(text, "enabled") == 0) {
        *value = true;
        return 0;
    }
    if (strcmp(text, "off") == 0 || strcmp(text, "false") == 0 || strcmp(text, "0") == 0 ||
        strcmp(text, "disable") == 0 || strcmp(text, "disabled") == 0) {
        *value = false;
        return 0;
    }
    return -1;
}

static int parse_options(int argc, char **argv, options_t *options)
{
    int index;
    uint64_t parsed;
    if (options == NULL) {
        return -1;
    }
    *options = (options_t){
        .backend = "mock",
        .device = "/dev/mem",
        .base = UINT64_C(0x43c00000),
        .span = 0x1000u,
        .json = false,
        .command_index = 1,
    };
    for (index = 1; index < argc; ++index) {
        if (strcmp(argv[index], "--json") == 0) {
            options->json = true;
        } else if (strcmp(argv[index], "--backend") == 0 && index + 1 < argc) {
            options->backend = argv[++index];
        } else if (strcmp(argv[index], "--device") == 0 && index + 1 < argc) {
            options->device = argv[++index];
        } else if (strcmp(argv[index], "--base") == 0 && index + 1 < argc) {
            if (parse_u64(argv[++index], &options->base) != 0) {
                return -1;
            }
        } else if (strcmp(argv[index], "--span") == 0 && index + 1 < argc) {
            if (parse_u64(argv[++index], &parsed) != 0 || parsed > SIZE_MAX) {
                return -1;
            }
            options->span = (size_t)parsed;
        } else if (argv[index][0] == '-') {
            return -1;
        } else {
            options->command_index = index;
            return 0;
        }
    }
    return -1;
}

static void print_status(const retro_status_t *status, bool json)
{
    if (json) {
        printf("{\"active_version\":%" PRIu32 ",\"capabilities\":\"0x%08" PRIx32
               "\",\"commit_pending\":%s,\"core_id\":\"0x%08" PRIx32
               "\",\"counters\":{\"commits\":%" PRIu32 ",\"frames\":%" PRIu32
               ",\"lines\":%" PRIu32 ",\"pixels\":%" PRIu32
               ",\"protocol_errors\":%" PRIu32 ",\"saturations\":%" PRIu32
               "},\"input\":{\"height\":%" PRIu32 ",\"width\":%" PRIu32
               "},\"locked\":%s,\"pending_version\":%" PRIu32
               ",\"version\":\"%u.%u.%u\"}\n",
               status->active_version, status->capabilities,
               (status->video_status & RETRO_VIDEO_STATUS_COMMIT_PENDING_MASK) != 0u ? "true"
                                                                                     : "false",
               status->core_id, status->commit_count, status->frame_count, status->line_count,
               status->pixel_count, status->protocol_errors, status->saturation_count,
               status->input_height, status->input_width,
               (status->video_status & RETRO_VIDEO_STATUS_LOCKED_MASK) != 0u ? "true" : "false",
               status->pending_version, (unsigned)((status->version >> 24u) & 0xffu),
               (unsigned)((status->version >> 16u) & 0xffu), (unsigned)(status->version & 0xffffu));
        return;
    }
    printf("core_id: 0x%08" PRIx32 "\n", status->core_id);
    printf("version: %u.%u.%u\n", (unsigned)((status->version >> 24u) & 0xffu),
           (unsigned)((status->version >> 16u) & 0xffu), (unsigned)(status->version & 0xffffu));
    printf("capabilities: 0x%08" PRIx32 "\n", status->capabilities);
    printf("input: %" PRIu32 "x%" PRIu32 " locked=%s\n", status->input_width,
           status->input_height,
           (status->video_status & RETRO_VIDEO_STATUS_LOCKED_MASK) != 0u ? "yes" : "no");
    printf("config: pending=%" PRIu32 " active=%" PRIu32 " commit_pending=%s\n",
           status->pending_version, status->active_version,
           (status->video_status & RETRO_VIDEO_STATUS_COMMIT_PENDING_MASK) != 0u ? "yes" : "no");
    printf("counters: frames=%" PRIu32 " lines=%" PRIu32 " pixels=%" PRIu32
           " errors=%" PRIu32 " saturations=%" PRIu32 " commits=%" PRIu32 "\n",
           status->frame_count, status->line_count, status->pixel_count, status->protocol_errors,
           status->saturation_count, status->commit_count);
}

static int report_error(const char *operation, int status)
{
    fprintf(stderr, "retroctl: %s: %s\n", operation, retro_error_string(status));
    if (status == RETRO_ERR_IDENTITY) {
        return EXIT_IDENTITY_ERROR;
    }
    if (status == RETRO_ERR_IO) {
        return EXIT_MMIO_ERROR;
    }
    return EXIT_OPERATION_ERROR;
}

static int command_status(retro_device_t *device, bool json)
{
    retro_status_t status;
    int result = retro_device_status(device, &status);
    if (result != RETRO_OK) {
        return report_error("status", result);
    }
    print_status(&status, json);
    return EXIT_SUCCESS;
}

static int command_commit(retro_device_t *device, bool json)
{
    uint32_t version;
    int status = retro_device_commit(device, true, 1000u, &version);
    if (status != RETRO_OK) {
        return report_error("commit", status);
    }
    if (json) {
        printf("{\"active_version\":%" PRIu32 "}\n", version);
    } else {
        printf("active configuration version: %" PRIu32 "\n", version);
    }
    return EXIT_SUCCESS;
}

static int run_command(retro_device_t *device, int argc, char **argv, const options_t *options)
{
    const char *command = argv[options->command_index];
    int remaining = argc - options->command_index - 1;
    char **arguments = &argv[options->command_index + 1];
    uint32_t version;
    int64_t value;
    bool boolean_value;
    int status;
    if (strcmp(command, "status") == 0 && remaining == 0) {
        return command_status(device, options->json);
    }
    if (strcmp(command, "reset") == 0 && remaining == 0) {
        status = retro_device_soft_reset(device);
        if (status != RETRO_OK) {
            return report_error("reset", status);
        }
        puts(options->json ? "{\"reset\":true}" : "core reset to bypass-safe defaults");
        return EXIT_SUCCESS;
    }
    if (strcmp(command, "bypass") == 0 && remaining == 1) {
        if (parse_bool(arguments[0], &boolean_value) != 0) {
            return EXIT_USAGE_ERROR;
        }
        status = retro_device_bypass(device, boolean_value, &version);
        if (status == RETRO_OK) {
            status = retro_device_commit(device, true, 1000u, &version);
        }
        if (status != RETRO_OK) {
            return report_error("bypass", status);
        }
        printf(options->json ? "{\"bypass\":%s,\"version\":%" PRIu32 "}\n"
                             : "bypass %s at version %" PRIu32 "\n",
               boolean_value ? (options->json ? "true" : "on")
                             : (options->json ? "false" : "off"),
               version);
        return EXIT_SUCCESS;
    }
    if (strcmp(command, "set") == 0 && remaining == 2) {
        if (parse_i64(arguments[1], &value) != 0) {
            return EXIT_USAGE_ERROR;
        }
        status = retro_device_set_named(device, arguments[0], value, &version);
        if (status != RETRO_OK) {
            return report_error("set", status);
        }
        if (options->json) {
            printf("{\"pending_version\":%" PRIu32 ",\"register\":\"%s\"}\n", version,
                   arguments[0]);
        } else {
            printf("%s updated; pending version %" PRIu32 "\n", arguments[0], version);
        }
        return EXIT_SUCCESS;
    }
    if (strcmp(command, "commit") == 0 && remaining == 0) {
        return command_commit(device, options->json);
    }
    if (strcmp(command, "preset") == 0 && remaining >= 1) {
        if (strcmp(arguments[0], "list") == 0 && remaining == 1) {
            size_t index;
            if (options->json) {
                putchar('[');
            }
            for (index = 0; index < retro_preset_count(); ++index) {
                const retro_named_preset_t *preset = retro_preset_at(index);
                if (options->json) {
                    printf("%s\"%s\"", index == 0u ? "" : ",", preset->name);
                } else {
                    printf("%s\t%s\n", preset->name, preset->description);
                }
            }
            if (options->json) {
                puts("]");
            }
            return EXIT_SUCCESS;
        }
        if (strcmp(arguments[0], "load") == 0 && remaining == 2) {
            const retro_named_preset_t *preset = retro_preset_find(arguments[1]);
            if (preset == NULL) {
                return report_error("preset load", RETRO_ERR_UNSUPPORTED);
            }
            status = retro_device_configure(device, &preset->config, &version);
            if (status == RETRO_OK) {
                status = retro_device_commit(device, true, 1000u, &version);
            }
            if (status != RETRO_OK) {
                return report_error("preset load", status);
            }
            printf(options->json ? "{\"preset\":\"%s\",\"version\":%" PRIu32 "}\n"
                                 : "loaded %s at version %" PRIu32 "\n",
                   preset->name, version);
            return EXIT_SUCCESS;
        }
    }
    if (strcmp(command, "effect") == 0 && remaining >= 1) {
        if (strcmp(arguments[0], "list") == 0 && remaining == 1) {
            puts(options->json ? "[\"color\",\"fir\",\"chroma_blur\",\"chroma_delay\"]"
                               : "color\nfir\nchroma_blur\nchroma_delay");
            return EXIT_SUCCESS;
        }
        if (strcmp(arguments[0], "set") == 0 && remaining == 4) {
            if (parse_bool(arguments[3], &boolean_value) == 0) {
                value = boolean_value ? 1 : 0;
            } else if (parse_i64(arguments[3], &value) != 0) {
                return EXIT_USAGE_ERROR;
            }
            status = retro_device_effect_set(device, arguments[1], arguments[2], value, &version);
            if (status != RETRO_OK) {
                return report_error("effect set", status);
            }
            printf(options->json
                       ? "{\"effect\":\"%s\",\"parameter\":\"%s\",\"pending_version\":%" PRIu32
                         "}\n"
                       : "%s.%s updated; pending version %" PRIu32 "\n",
                   arguments[1], arguments[2], version);
            return EXIT_SUCCESS;
        }
    }
    if (strcmp(command, "monitor") == 0 && remaining <= 1) {
        uint64_t count = 0u;
        uint64_t index = 0u;
        struct timespec pause = {.tv_sec = 1, .tv_nsec = 0};
        if (remaining == 1 && parse_u64(arguments[0], &count) != 0) {
            return EXIT_USAGE_ERROR;
        }
        while (count == 0u || index < count) {
            int result = command_status(device, options->json);
            if (result != EXIT_SUCCESS) {
                return result;
            }
            ++index;
            if (count == 0u || index < count) {
                (void)nanosleep(&pause, NULL);
            }
        }
        return EXIT_SUCCESS;
    }
    usage(stderr);
    return EXIT_USAGE_ERROR;
}

int main(int argc, char **argv)
{
    options_t options;
    retro_mmio_t mmio = {0};
    retro_device_t device;
    int status;
    int exit_status;
    if (parse_options(argc, argv, &options) != 0) {
        usage(stderr);
        return EXIT_USAGE_ERROR;
    }
    if (strcmp(options.backend, "mock") == 0) {
        status = retro_mmio_open_mock(&mmio, true);
    } else if (strcmp(options.backend, "devmem") == 0) {
        status = retro_mmio_open_devmem(&mmio, options.base, options.span, options.device);
    } else {
        fprintf(stderr, "retroctl: unknown backend %s\n", options.backend);
        return EXIT_USAGE_ERROR;
    }
    if (status != 0) {
        fprintf(stderr, "retroctl: cannot open %s backend: %s\n", options.backend, strerror(errno));
        return EXIT_MMIO_ERROR;
    }
    status = retro_device_init(&device, &mmio, true);
    if (status != RETRO_OK) {
        exit_status = report_error("initialize", status);
    } else {
        exit_status = run_command(&device, argc, argv, &options);
    }
    retro_mmio_close(&mmio);
    return exit_status;
}
