#include "retro_mmio.h"

#include "retro_video_regs.h"

#include <errno.h>
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#define RETRO_MOCK_SPAN 0x1000u
#define RETRO_MOCK_WORDS (RETRO_MOCK_SPAN / sizeof(uint32_t))

typedef struct mock_context {
    uint32_t words[RETRO_MOCK_WORDS];
    bool auto_commit;
    bool commit_pending;
    bool locked;
} mock_context_t;

typedef struct devmem_context {
    int file_descriptor;
    void *mapping;
    size_t mapping_length;
    size_t page_offset;
    size_t span;
} devmem_context_t;

static void mock_reset(mock_context_t *context)
{
    bool auto_commit = context->auto_commit;
    memset(context, 0, sizeof(*context));
    context->auto_commit = auto_commit;
    context->words[RETRO_REG_CORE_ID / 4u] = RETRO_RESET_CORE_ID;
    context->words[RETRO_REG_VERSION / 4u] = RETRO_RESET_VERSION;
    context->words[RETRO_REG_CAPABILITIES / 4u] = RETRO_RESET_CAPABILITIES;
    context->words[RETRO_REG_GLOBAL_CONTROL / 4u] = RETRO_RESET_GLOBAL_CONTROL;
    context->words[RETRO_REG_MODULE_ENABLE / 4u] = RETRO_RESET_MODULE_ENABLE;
    context->words[RETRO_REG_PENDING_VERSION / 4u] = RETRO_RESET_PENDING_VERSION;
    context->words[RETRO_REG_ACTIVE_VERSION / 4u] = RETRO_RESET_ACTIVE_VERSION;
    context->words[RETRO_REG_INPUT_WIDTH / 4u] = RETRO_RESET_INPUT_WIDTH;
    context->words[RETRO_REG_INPUT_HEIGHT / 4u] = RETRO_RESET_INPUT_HEIGHT;
    context->words[RETRO_REG_FRAME_COUNT / 4u] = RETRO_RESET_FRAME_COUNT;
    context->words[RETRO_REG_LINE_COUNT / 4u] = RETRO_RESET_LINE_COUNT;
    context->words[RETRO_REG_PIXEL_COUNT / 4u] = RETRO_RESET_PIXEL_COUNT;
    context->words[RETRO_REG_PROTOCOL_ERRORS / 4u] = RETRO_RESET_PROTOCOL_ERRORS;
    context->words[RETRO_REG_SATURATION_COUNT / 4u] = RETRO_RESET_SATURATION_COUNT;
    context->words[RETRO_REG_VIDEO_STATUS / 4u] = RETRO_RESET_VIDEO_STATUS;
    context->words[RETRO_REG_COMMIT_COUNT / 4u] = RETRO_RESET_COMMIT_COUNT;
    context->words[RETRO_REG_LUMA_FIR_SIDE / 4u] = RETRO_RESET_LUMA_FIR_SIDE;
    context->words[RETRO_REG_LUMA_FIR_CENTER / 4u] = RETRO_RESET_LUMA_FIR_CENTER;
    context->words[RETRO_REG_CHROMA_FIR_SIDE / 4u] = RETRO_RESET_CHROMA_FIR_SIDE;
    context->words[RETRO_REG_CHROMA_FIR_CENTER / 4u] = RETRO_RESET_CHROMA_FIR_CENTER;
    context->words[RETRO_REG_CHROMA_DELAY / 4u] = RETRO_RESET_CHROMA_DELAY;
    context->words[RETRO_REG_LUMA_OFFSET / 4u] = RETRO_RESET_LUMA_OFFSET;
    context->words[RETRO_REG_SATURATION_Q1_7 / 4u] = RETRO_RESET_SATURATION_Q1_7;
}

static int register_access(uint32_t offset)
{
    switch (offset) {
    case RETRO_REG_CORE_ID:
    case RETRO_REG_VERSION:
    case RETRO_REG_CAPABILITIES:
    case RETRO_REG_ACTIVE_VERSION:
    case RETRO_REG_INPUT_WIDTH:
    case RETRO_REG_INPUT_HEIGHT:
    case RETRO_REG_FRAME_COUNT:
    case RETRO_REG_LINE_COUNT:
    case RETRO_REG_PIXEL_COUNT:
    case RETRO_REG_PROTOCOL_ERRORS:
    case RETRO_REG_SATURATION_COUNT:
    case RETRO_REG_VIDEO_STATUS:
    case RETRO_REG_COMMIT_COUNT:
        return 1;
    case RETRO_REG_COMMIT:
    case RETRO_REG_SOFT_RESET:
        return 2;
    case RETRO_REG_GLOBAL_CONTROL:
    case RETRO_REG_MODULE_ENABLE:
    case RETRO_REG_PENDING_VERSION:
    case RETRO_REG_LUMA_FIR_SIDE:
    case RETRO_REG_LUMA_FIR_CENTER:
    case RETRO_REG_CHROMA_FIR_SIDE:
    case RETRO_REG_CHROMA_FIR_CENTER:
    case RETRO_REG_CHROMA_DELAY:
    case RETRO_REG_LUMA_OFFSET:
    case RETRO_REG_SATURATION_Q1_7:
        return 3;
    default:
        return 0;
    }
}

static int mock_position(uint32_t offset, size_t *index)
{
    if (index == NULL || (offset & 3u) != 0u || offset >= RETRO_MOCK_SPAN ||
        register_access(offset) == 0) {
        errno = EINVAL;
        return -1;
    }
    *index = offset / sizeof(uint32_t);
    return 0;
}

static int mock_apply(mock_context_t *context)
{
    if (context == NULL || !context->commit_pending) {
        errno = EINVAL;
        return -1;
    }
    context->words[RETRO_REG_ACTIVE_VERSION / 4u] =
        context->words[RETRO_REG_PENDING_VERSION / 4u];
    context->words[RETRO_REG_COMMIT_COUNT / 4u] += 1u;
    context->commit_pending = false;
    return 0;
}

static int mock_read(void *opaque, uint32_t offset, uint32_t *value)
{
    mock_context_t *context = opaque;
    size_t index;
    if (context == NULL || value == NULL || mock_position(offset, &index) != 0) {
        return -1;
    }
    if (offset == RETRO_REG_COMMIT) {
        *value = 0u;
    } else if (offset == RETRO_REG_VIDEO_STATUS) {
        uint32_t status = context->words[index] &
                          ~(RETRO_VIDEO_STATUS_LOCKED_MASK |
                            RETRO_VIDEO_STATUS_COMMIT_PENDING_MASK);
        if (context->locked) {
            status |= RETRO_VIDEO_STATUS_LOCKED_MASK;
        }
        if (context->commit_pending) {
            status |= RETRO_VIDEO_STATUS_COMMIT_PENDING_MASK;
        }
        *value = status;
    } else {
        *value = context->words[index];
    }
    return 0;
}

static int mock_write(void *opaque, uint32_t offset, uint32_t value)
{
    mock_context_t *context = opaque;
    size_t index;
    int access;
    if (context == NULL || mock_position(offset, &index) != 0) {
        return -1;
    }
    access = register_access(offset);
    if (access == 1) {
        errno = EACCES;
        return -1;
    }
    if (offset == RETRO_REG_COMMIT) {
        if ((value & RETRO_COMMIT_REQUEST_MASK) != 0u) {
            context->commit_pending = true;
            if (context->auto_commit) {
                return mock_apply(context);
            }
        }
        return 0;
    }
    if (offset == RETRO_REG_SOFT_RESET) {
        if ((value & RETRO_SOFT_RESET_REQUEST_MASK) != 0u) {
            mock_reset(context);
        }
        return 0;
    }
    context->words[index] = value;
    return 0;
}

static void mock_close(void *opaque)
{
    free(opaque);
}

static int devmem_position(devmem_context_t *context, uint32_t offset, size_t *position)
{
    if (context == NULL || position == NULL || (offset & 3u) != 0u ||
        (size_t)offset > context->span - sizeof(uint32_t)) {
        errno = EINVAL;
        return -1;
    }
    *position = context->page_offset + offset;
    return 0;
}

static int devmem_read(void *opaque, uint32_t offset, uint32_t *value)
{
    devmem_context_t *context = opaque;
    size_t position;
    volatile uint32_t *address;
    if (value == NULL || devmem_position(context, offset, &position) != 0) {
        return -1;
    }
    address = (volatile uint32_t *)((unsigned char *)context->mapping + position);
    __sync_synchronize();
    *value = *address;
    __sync_synchronize();
    return 0;
}

static int devmem_write(void *opaque, uint32_t offset, uint32_t value)
{
    devmem_context_t *context = opaque;
    size_t position;
    volatile uint32_t *address;
    if (devmem_position(context, offset, &position) != 0) {
        return -1;
    }
    address = (volatile uint32_t *)((unsigned char *)context->mapping + position);
    *address = value;
    __sync_synchronize();
    return 0;
}

static void devmem_close(void *opaque)
{
    devmem_context_t *context = opaque;
    if (context == NULL) {
        return;
    }
    if (context->mapping != MAP_FAILED) {
        (void)munmap(context->mapping, context->mapping_length);
    }
    if (context->file_descriptor >= 0) {
        (void)close(context->file_descriptor);
    }
    free(context);
}

int retro_mmio_read32(retro_mmio_t *mmio, uint32_t offset, uint32_t *value)
{
    if (mmio == NULL || mmio->read == NULL || value == NULL) {
        errno = EINVAL;
        return -1;
    }
    return mmio->read(mmio->context, offset, value);
}

int retro_mmio_write32(retro_mmio_t *mmio, uint32_t offset, uint32_t value)
{
    if (mmio == NULL || mmio->write == NULL) {
        errno = EINVAL;
        return -1;
    }
    return mmio->write(mmio->context, offset, value);
}

void retro_mmio_close(retro_mmio_t *mmio)
{
    if (mmio != NULL && mmio->close != NULL) {
        mmio->close(mmio->context);
        memset(mmio, 0, sizeof(*mmio));
    }
}

int retro_mmio_open_mock(retro_mmio_t *mmio, bool auto_commit)
{
    mock_context_t *context;
    if (mmio == NULL) {
        errno = EINVAL;
        return -1;
    }
    context = calloc(1u, sizeof(*context));
    if (context == NULL) {
        return -1;
    }
    context->auto_commit = auto_commit;
    mock_reset(context);
    mmio->context = context;
    mmio->read = mock_read;
    mmio->write = mock_write;
    mmio->close = mock_close;
    return 0;
}

int retro_mmio_mock_apply_commit(retro_mmio_t *mmio)
{
    if (mmio == NULL || mmio->read != mock_read) {
        errno = EINVAL;
        return -1;
    }
    return mock_apply(mmio->context);
}

int retro_mmio_mock_set(retro_mmio_t *mmio, uint32_t offset, uint32_t value)
{
    mock_context_t *context;
    size_t index;
    if (mmio == NULL || mmio->read != mock_read || mock_position(offset, &index) != 0) {
        errno = EINVAL;
        return -1;
    }
    context = mmio->context;
    context->words[index] = value;
    return 0;
}

int retro_mmio_mock_set_locked(retro_mmio_t *mmio, bool locked)
{
    mock_context_t *context;
    if (mmio == NULL || mmio->read != mock_read) {
        errno = EINVAL;
        return -1;
    }
    context = mmio->context;
    context->locked = locked;
    return 0;
}

int retro_mmio_open_devmem(retro_mmio_t *mmio, uint64_t base_address, size_t span,
                           const char *device_path)
{
    devmem_context_t *context;
    long page_size;
    uint64_t page_base;
    if (mmio == NULL || span < sizeof(uint32_t) || device_path == NULL) {
        errno = EINVAL;
        return -1;
    }
    page_size = sysconf(_SC_PAGESIZE);
    if (page_size <= 0) {
        return -1;
    }
    context = calloc(1u, sizeof(*context));
    if (context == NULL) {
        return -1;
    }
    context->file_descriptor = -1;
    context->mapping = MAP_FAILED;
    page_base = base_address & ~((uint64_t)page_size - 1u);
    context->page_offset = (size_t)(base_address - page_base);
    if (span > SIZE_MAX - context->page_offset) {
        free(context);
        errno = EOVERFLOW;
        return -1;
    }
    context->mapping_length = context->page_offset + span;
    context->span = span;
    context->file_descriptor = open(device_path, O_RDWR | O_SYNC);
    if (context->file_descriptor < 0) {
        devmem_close(context);
        return -1;
    }
    context->mapping = mmap(NULL, context->mapping_length, PROT_READ | PROT_WRITE, MAP_SHARED,
                            context->file_descriptor, (off_t)page_base);
    if (context->mapping == MAP_FAILED) {
        devmem_close(context);
        return -1;
    }
    mmio->context = context;
    mmio->read = devmem_read;
    mmio->write = devmem_write;
    mmio->close = devmem_close;
    return 0;
}
