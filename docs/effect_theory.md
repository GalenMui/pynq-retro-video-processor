# Effect theory

This project keeps historically different mechanisms separate. A pleasing preset may combine them, but names and controls should not imply that film grain came from a CRT or that horizontal chroma bleed came from phosphor.

## Source and film characteristics

Photographed cels, film stock, optical printing, telecine, and archive condition can contribute grain, mild softness, exposure variation, halation around highlights, dust/scratches, and slow gate movement. These are source/transfer effects. They are deferred until the streaming signal path is correct; spatial grain and sparse defects can be bounded stream operations, while convincing gate weave and temporally coherent film behavior likely need line or frame storage.

## Signal and recording characteristics

Composite encoding places luminance and chrominance into unequal bandwidths. Practical recording/playback adds delay, ringing, noise, horizontal time-base errors, dropouts, tracking bands, head-switching disruption, and saturation/contrast loss. Milestone 1 models only a conservative subset: unequal horizontal bandwidth, relative chroma delay, and simple color controls. It does not encode or decode an NTSC subcarrier and therefore does not claim accurate dot crawl or cross-color behavior.

## Display characteristics

A CRT scans an intensity-modulated electron beam across a phosphor surface. Scanline appearance depends on beam profile, spot size/focus, drive level, phosphor/mask structure, viewing scale, and camera/display resampling. Bloom, convergence, defocus, vignette, overscan, rounded visible area, and geometric deflection are display effects. They are not part of the Milestone 1 composite path.

## Implemented: RGB and luma/chroma conversion

The fixed-point model uses a full-range, BT.601-derived transform with eight fractional coefficient bits:

```text
Y  = sat8(( 77R + 150G +  29B + 128) >> 8)
Cb = sat8((−43R −  85G + 128B + 128) >> 8 + 128)
Cr = sat8((128R − 107G −  21B + 128) >> 8 + 128)
```

The implementation groups the offset outside the rounded signed chroma expression; exact operator order is normative in [fixed point](fixed_point.md). Inverse coefficients are:

```text
R = sat8(Y + ((359(Cr−128) + 128) >> 8))
G = sat8(Y − (( 88(Cb−128) + 183(Cr−128) + 128) >> 8))
B = sat8(Y + ((454(Cb−128) + 128) >> 8))
```

These small integers are a hardware-oriented approximation, not an interchange colorimetry claim. RGB round trip is close but not exact; clean bypass uses the original pixel sidecar.

## Implemented: unequal horizontal bandwidth

Composite-like softness is represented by separate causal symmetric three-tap FIRs. Chroma presets use larger side taps and a smaller center tap than luma, so colored edges spread more strongly in the horizontal direction. A unit-DC kernel satisfies:

```text
2 × side + center = 256
```

For example, Milestone 1 `composite_anime` uses `[24, 208, 24]/256` for luma and `[64, 128, 64]/256` for each chroma channel. The FIR is line-local with replicated left boundaries. It has no vertical filtering, subcarrier phase, comb filtering, or time-base error.

Tests use impulses, steps, alternating patterns, constants, and saturated color edges. Frequency-response analysis is generated from the exact quantized taps; correctness comparisons use the fixed-point oracle, not the smoother floating model.

## Implemented: chroma delay

Relative component delay is a colored-edge displacement, not a blur. The hardware makes signed software values causal by adding a two-pixel common delay and selecting an older/newer chroma history tap relative to luma. Positive values make chroma lag toward increasing `x`; negative values make it lead. Line-start replication avoids borrowing chroma from the previous line.

Tests use red/cyan and blue/yellow vertical edges in both directions, every signed setting, short lines, and randomized stalls.

## Implemented: color controls

Milestone 1 applies a signed code-value luma offset and Q1.7 scaling around neutral chroma:

```text
Y′  = sat8(Y + luma_offset)
Cb′ = sat8(128 + round_shift((Cb − 128) × saturation_q1_7, 7))
Cr′ = sat8(128 + round_shift((Cr − 128) × saturation_q1_7, 7))
```

`128` is unity saturation. The preset named `vhs_fansub_preview` reduces this value and lifts luma, but it is explicitly not a full VHS model.

## Planned: luma ringing

Ringing will use a restrained signed FIR or delayed edge difference with bounded overshoot/undershoot. Strength must reach an arithmetic identity at zero, and tests will cover black↔white steps and clipping. It represents bandwidth/phase behavior in a signal path rather than a CRT beam.

## Planned: brightness-dependent scanlines

A scanline model will multiply RGB by a gain selected from row phase and luma. Minimum gain, strength, phase, brightness dependence, and spacing will be independent parameters. Brighter regions may raise the dark-row gain or widen the bright beam contribution. Alternately blacking every second row is rejected because it ignores beam intensity and produces an exaggerated fixed grille.

## Planned: noise

A synthesizable LFSR will provide separately bounded luma/chroma perturbations. Deterministic frame seeds make RTL comparison reproducible; free-running mode is for live viewing. Saturation is mandatory. Strong temporal faults, dropout spans, and tracking disruption remain later effects with separate models.

## Planned: framing and OSD

Framing can compare `(x,y)` with configurable active bounds, 4:3 guides, pillarbox borders, overscan crop, and a simple rounded-region equation. It replaces border pixels but never remaps arbitrary coordinates. A small clean hardware OSD follows all visual effects so status remains readable.

## Limitations and naming discipline

- Preset names describe an artistic target, not measurement-equivalent historical equipment.
- No shader code or external filter coefficients have been copied.
- Full-range YCbCr arithmetic is internal and does not change HDMI signaling colorimetry by itself.
- All current spatial effects are horizontal and causal.
- Real anime or animation may be used locally, but copyrighted media stays outside the repository; committed examples are generated patterns.
