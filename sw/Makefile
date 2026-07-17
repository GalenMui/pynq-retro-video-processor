CC ?= gcc
CFLAGS ?= -O2
CFLAGS += -std=c11 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Wpedantic -Werror -Iinclude
LDFLAGS ?=

BUILD_DIR := build
LIB_SOURCES := src/retro_mmio.c src/retro_device.c src/retro_presets_generated.c
LIB_OBJECTS := $(patsubst src/%.c,$(BUILD_DIR)/%.o,$(LIB_SOURCES))

.PHONY: all test clean

all: $(BUILD_DIR)/retroctl

$(BUILD_DIR):
	mkdir -p $@

$(BUILD_DIR)/%.o: src/%.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/retroctl.o: src/retroctl.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/retroctl: $(LIB_OBJECTS) $(BUILD_DIR)/retroctl.o
	$(CC) $(LDFLAGS) $^ -o $@

$(BUILD_DIR)/test_retro.o: tests/test_retro.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR)/test_retro: $(LIB_OBJECTS) $(BUILD_DIR)/test_retro.o
	$(CC) $(LDFLAGS) $^ -o $@

test: $(BUILD_DIR)/test_retro $(BUILD_DIR)/retroctl
	$(BUILD_DIR)/test_retro
	$(BUILD_DIR)/retroctl --json status >/dev/null
	$(BUILD_DIR)/retroctl --json reset >/dev/null
	$(BUILD_DIR)/retroctl --json preset list >/dev/null
	$(BUILD_DIR)/retroctl --json preset load composite_anime >/dev/null
	$(BUILD_DIR)/retroctl effect set chroma_blur strength 48 >/dev/null

clean:
	rm -rf $(BUILD_DIR)
