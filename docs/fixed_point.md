# Fixed-point specification

This document is normative for Python-versus-RTL comparisons. The floating exploratory model may use higher precision and centered filters; it is not the verification oracle.

## General rules

- Pixel components are unsigned 8-bit integers in `[0,255]`.
- Intermediate arithmetic is signed and wide enough that no listed expression overflows.
- `sat8(v)` returns 0 below zero, 255 above 255, otherwise `v`.
- `>>>` is an arithmetic right shift.
- A positive half-LSB is added before each specified right shift. For negative values this matches the Python arithmetic-shift expression and is intentionally not banker’s rounding.
- Saturation occurs at the output of each named stage, not after an entire frame.
- Horizontal state changes only when the corresponding AXI beat is accepted.

## Color packing

External RGB is `{R,G,B}` from most- to least-significant byte. Internal processed color is `{Y,Cb,Cr}` in the same byte order. The upper 24 internal payload bits carry the untouched original RGB.

## Forward matrix

```text
y_acc  =  77R + 150G +  29B
cb_acc = −43R −  85G + 128B
cr_acc = 128R − 107G −  21B

Y  = sat8((y_acc  + 128) >>> 8)
Cb = sat8(((cb_acc + 128) >>> 8) + 128)
Cr = sat8(((cr_acc + 128) >>> 8) + 128)
```

The coefficient scale is 256. Worst-case accumulators fit in signed 18 bits; RTL uses wider signed temporaries for tool portability.

## FIR

Side and center coefficients are signed 10-bit Q2.8 values. For each channel:

```text
acc = side × current + center × previous_1 + side × previous_2
out = sat8((acc + 128) >>> 8)
```

At the first accepted sample after reset or EOL, `previous_1 = previous_2 = current` for the expression and history. Disabled mode outputs `current` but still refreshes histories, so enabling at a future frame begins from that frame’s real line state.

## Chroma delay

The enabled stage keeps current plus four old samples per channel. On the first pixel of each line every history position is conceptually current. Thereafter:

```text
Yout  = Y_history[2]
Cbout = Cb_history[2 + signed_delay]
Crout = Cr_history[2 + signed_delay]
```

Index zero is current. Delay is clamped to `[-2,2]` by software and defensively by hardware. Disabled mode outputs current.

## Color controls

Luma offset is signed 9-bit. Saturation is unsigned Q1.7:

```text
Yout  = sat8(Y + offset)
Cbout = sat8((((Cb − 128) × saturation + 64) >>> 7) + 128)
Crout = sat8((((Cr − 128) × saturation + 64) >>> 7) + 128)
```

Disabled mode outputs current.

## Inverse matrix

```text
dcb = Cb − 128
dcr = Cr − 128

R = sat8(Y + ((359dcr + 128) >>> 8))
G = sat8(Y − ((88dcb + 183dcr + 128) >>> 8))
B = sat8(Y + ((454dcb + 128) >>> 8))
```

A saturation event is attached to the output beat when any pre-saturation `R`, `G`, or `B` value lies outside `[0,255]`.

## Configuration widths

| Value | Encoding | Legal software range |
|---|---|---:|
| FIR side/center | signed Q2.8 in 10 bits | −512…511 raw |
| chroma delay | signed 3-bit integer | −2…2 |
| luma offset | signed 9-bit integer | −128…127 |
| saturation | unsigned Q1.7 | 0…255 |

Generated control code rejects values outside the documented semantic range rather than silently truncating.
