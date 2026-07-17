#ifndef RETRO_MMIO_H
#define RETRO_MMIO_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct retro_mmio retro_mmio_t;

typedef int (*retro_mmio_read_fn)(void *context, uint32_t offset, uint32_t *value);
typedef int (*retro_mmio_write_fn)(void *context, uint32_t offset, uint32_t value);
typedef void (*retro_mmio_close_fn)(void *context);

struct retro_mmio {
    void *context;
    retro_mmio_read_fn read;
    retro_mmio_write_fn write;
    retro_mmio_close_fn close;
};

int retro_mmio_read32(retro_mmio_t *mmio, uint32_t offset, uint32_t *value);
int retro_mmio_write32(retro_mmio_t *mmio, uint32_t offset, uint32_t value);
void retro_mmio_close(retro_mmio_t *mmio);

int retro_mmio_open_mock(retro_mmio_t *mmio, bool auto_commit);
int retro_mmio_mock_apply_commit(retro_mmio_t *mmio);
int retro_mmio_mock_set(retro_mmio_t *mmio, uint32_t offset, uint32_t value);
int retro_mmio_mock_set_locked(retro_mmio_t *mmio, bool locked);

int retro_mmio_open_devmem(retro_mmio_t *mmio, uint64_t base_address, size_t span,
                           const char *device_path);

#endif /* RETRO_MMIO_H */
