# PYNQ-Z2 bring-up plan

This procedure is prepared but unexecuted. It becomes authoritative only after an integrated `.bit`/`.hwh` pair is built from a pinned PYNQ release and the commands are validated on the board.

## Physical setup

1. Power the PYNQ-Z2 from its supported supply and boot the intended PYNQ image from microSD.
2. Connect the laptop’s unprotected desktop/video output to the board connector labeled **HDMI IN**.
3. Connect the board connector labeled **HDMI OUT** to a monitor that accepts 1280×720 at 60 Hz.
4. Connect Ethernet/USB networking for SSH and a serial console if available.
5. Configure the laptop explicitly for 1280×720, 60 Hz, RGB desktop output. Disable HDCP-required playback and use generated patterns or local files.
6. Boot and establish SSH before loading a development overlay so recovery remains available if video lock is lost.

Do not swap the identically shaped HDMI ports by cable position alone; use the board silkscreen/reference manual.

## Planned artifact set

- `retro_video.bit`
- matching `retro_video.hwh`
- Python `retro_video` package
- `config/presets/*.yaml`
- native ARM `retroctl`
- version manifest with PYNQ image, Vivado release, source commit, build timestamp, and report hashes

Deployment will use the user’s existing SSH host entry and a repository script that copies only this explicit artifact list. It will not edit SSH keys or global host configuration.

After an integrated build and ARM-native `retroctl` exist in one artifact directory, deployment is:

```bash
./scripts/board/deploy_pynq.sh path/to/artifacts pynq /home/xilinx/retro-video
```

The script refuses to run unless `retro_video.bit`, `retro_video.hwh`, and `retroctl` exist, then copies those files plus repository presets and the Python package through the existing `pynq` SSH alias. It does not load the overlay automatically. The script was syntax-checked on the host but could not be board-validated in this task.

## Planned acceptance sequence

1. Verify `.bit` and `.hwh` correspond and inspect the AXI base address.
2. Load through `pynq.Overlay`, validate core ID/version/capabilities, and leave exact bypass active.
3. Start HDMI input, wait for frontend pixel-clock/timing lock, and configure HDMI output for detected 720p60 timing.
4. Read status twice and confirm frame/line/pixel counters advance without protocol errors.
5. Display generated color bars and a fine checkerboard; compare direct monitor output with bypass output.
6. Commit luma FIR only, chroma FIR only, then signed chroma delay while observing colored edges.
7. Load `composite_anime`, commit at SOF, and confirm active version/commit count.
8. Return to `clean_digital`, then run a timed stability monitor that records lock changes, errors, saturation, and uptime.

Expected console evidence is a valid core ID, active 1280×720 geometry, advancing frame count, lock asserted, and zero protocol errors for a correctly configured source. No LED meaning will be promised until the integrated design deliberately assigns one.

## Loss-of-lock recovery

1. Return the core to bypass if MMIO remains responsive.
2. Stop the PYNQ HDMI input/output objects using their documented API.
3. Restore the laptop to 1280×720 at 60 Hz and reseat input before output cables.
4. Reinitialize the frontend and wait for lock; avoid repeatedly reprogramming PL while the source mode is unstable.
5. If control is lost, reload the known-good official base overlay over SSH.
6. If Linux or networking is unresponsive, shut down cleanly over serial/SSH when possible before power cycling.

Replacing an overlay invalidates existing MMIO objects; software must close mappings and recreate device objects after load.

## Current blockers

- No physical-board access has been established in this task.
- The host has no PYNQ runtime or PYNQ-Z2 board file.
- Official PYNQ HDMI IP repositories are not installed locally.
- Vivado 2025.2 compatibility with the chosen PYNQ release has not been demonstrated.
- The ARM utility can be host-tested with mock MMIO, but native/cross board compilation remains to be run.
