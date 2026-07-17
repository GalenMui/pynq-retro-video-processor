#include "retro_device.h"
#include "retro_presets.h"
#include "retro_video_regs.h"

#include <assert.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void test_defaults_and_identity(void)
{
    retro_mmio_t mmio = {0};
    retro_device_t device;
    retro_status_t status;
    retro_config_t config;
    assert(retro_mmio_open_mock(&mmio, true) == 0);
    assert(retro_device_init(&device, &mmio, true) == RETRO_OK);
    assert(retro_device_status(&device, &status) == RETRO_OK);
    assert(status.core_id == RETRO_CORE_ID);
    assert(status.input_width == 1280u);
    assert(status.input_height == 720u);
    assert(retro_device_get_config(&device, &config) == RETRO_OK);
    assert(config.global_enable);
    assert(config.global_bypass);
    assert(!config.fir_enable);
    retro_mmio_close(&mmio);
}

static void test_identity_failure(void)
{
    retro_mmio_t mmio = {0};
    retro_device_t device;
    assert(retro_mmio_open_mock(&mmio, true) == 0);
    assert(retro_mmio_mock_set(&mmio, RETRO_REG_CORE_ID, UINT32_C(0xdeadbeef)) == 0);
    assert(retro_device_init(&device, &mmio, true) == RETRO_ERR_IDENTITY);
    retro_mmio_close(&mmio);
}

static void test_preset_and_commit(void)
{
    retro_mmio_t mmio = {0};
    retro_device_t device;
    retro_config_t config;
    retro_status_t status;
    const retro_named_preset_t *preset;
    uint32_t version;
    assert(retro_mmio_open_mock(&mmio, true) == 0);
    assert(retro_device_init(&device, &mmio, true) == RETRO_OK);
    assert(retro_preset_count() == 4u);
    preset = retro_preset_find("composite_anime");
    assert(preset != NULL);
    assert(retro_device_configure(&device, &preset->config, &version) == RETRO_OK);
    assert(version == 1u);
    assert(retro_device_get_config(&device, &config) == RETRO_OK);
    assert(config.fir_enable && config.delay_enable && config.color_enable);
    assert(config.chroma_delay == 1);
    assert(retro_device_commit(&device, true, 100u, &version) == RETRO_OK);
    assert(version == 1u);
    assert(retro_device_status(&device, &status) == RETRO_OK);
    assert(status.active_version == 1u);
    assert(status.commit_count == 1u);
    retro_mmio_close(&mmio);
}

static void test_delayed_commit_and_timeout(void)
{
    retro_mmio_t mmio = {0};
    retro_device_t device;
    uint32_t version;
    assert(retro_mmio_open_mock(&mmio, false) == 0);
    assert(retro_device_init(&device, &mmio, true) == RETRO_OK);
    assert(retro_device_bypass(&device, false, &version) == RETRO_OK);
    assert(retro_device_commit(&device, false, 0u, &version) == RETRO_OK);
    assert(retro_mmio_mock_apply_commit(&mmio) == 0);
    assert(retro_device_commit(&device, true, 1u, &version) == RETRO_ERR_TIMEOUT);
    retro_mmio_close(&mmio);
}

static void test_named_and_effect_ranges(void)
{
    retro_mmio_t mmio = {0};
    retro_device_t device;
    retro_config_t config;
    uint32_t version;
    assert(retro_mmio_open_mock(&mmio, true) == 0);
    assert(retro_device_init(&device, &mmio, true) == RETRO_OK);
    assert(retro_device_set_named(&device, "LUMA_OFFSET", -128, &version) == RETRO_OK);
    assert(retro_device_set_named(&device, "LUMA_OFFSET", 128, &version) == RETRO_ERR_RANGE);
    assert(retro_device_set_named(&device, "CORE_ID", 0, &version) == RETRO_ERR_UNSUPPORTED);
    assert(retro_device_effect_set(&device, "chroma_blur", "strength", 48, &version) == RETRO_OK);
    assert(retro_device_effect_set(&device, "chroma_blur", "enable", 1, &version) == RETRO_OK);
    assert(retro_device_get_config(&device, &config) == RETRO_OK);
    assert(config.fir_enable);
    assert(config.chroma_side == 48 && config.chroma_center == 160);
    assert(retro_device_effect_set(&device, "noise", "amplitude", 3, &version) ==
           RETRO_ERR_UNSUPPORTED);
    retro_mmio_close(&mmio);
}

static void test_bounded_file_mapping(void)
{
    char path[] = "/tmp/retro_mmio_test_XXXXXX";
    retro_mmio_t mmio = {0};
    int file_descriptor = mkstemp(path);
    uint32_t value;
    assert(file_descriptor >= 0);
    assert(ftruncate(file_descriptor, 4096) == 0);
    assert(close(file_descriptor) == 0);
    assert(retro_mmio_open_devmem(&mmio, 0u, 4096u, path) == 0);
    assert(retro_mmio_write32(&mmio, 0x10u, UINT32_C(0x78563412)) == 0);
    assert(retro_mmio_read32(&mmio, 0x10u, &value) == 0);
    assert(value == UINT32_C(0x78563412));
    assert(retro_mmio_read32(&mmio, 4096u, &value) != 0);
    retro_mmio_close(&mmio);
    assert(unlink(path) == 0);
}

static void test_soft_reset(void)
{
    retro_mmio_t mmio = {0};
    retro_device_t device;
    retro_status_t status;
    retro_config_t config;
    uint32_t version;
    const retro_named_preset_t *preset;
    assert(retro_mmio_open_mock(&mmio, true) == 0);
    assert(retro_device_init(&device, &mmio, true) == RETRO_OK);
    preset = retro_preset_find("composite_anime");
    assert(preset != NULL);
    assert(retro_device_configure(&device, &preset->config, &version) == RETRO_OK);
    assert(retro_device_commit(&device, true, 100u, &version) == RETRO_OK);
    assert(retro_device_soft_reset(&device) == RETRO_OK);
    assert(retro_device_status(&device, &status) == RETRO_OK);
    assert(status.active_version == 0u && status.commit_count == 0u);
    assert(retro_device_get_config(&device, &config) == RETRO_OK);
    assert(config.global_bypass && !config.fir_enable);
    retro_mmio_close(&mmio);
}

int main(void)
{
    test_defaults_and_identity();
    test_identity_failure();
    test_preset_and_commit();
    test_delayed_commit_and_timeout();
    test_named_and_effect_ranges();
    test_bounded_file_mapping();
    test_soft_reset();
    puts("C control tests passed");
    return EXIT_SUCCESS;
}
