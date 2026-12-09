# Checkerboard preprocessing

Day 2 accepts native 8-bit grayscale PNGs through a frozen train/validation allowlist.
The original decoded array is read-only, and no resize or intensity fit is applied
to a cover. Patches are original-coordinate crops. A deterministic seed selects
their origins and defines whether an image enters each epoch's budget.

Global positions with even row-plus-column parity are reference pixels. Odd positions
are prediction targets. With patch origin `(r0, c0)`, the patch uses parity
`(r + c + r0 + c0) mod 2`. The input channels are the masked intensity divided
by 255 and the binary reference mask. This fixed scale needs no fitted statistics.
Targets are absent from both channels. The border of each training and validation
patch is excluded from loss and error comparisons. Convolutions use zero extension
outside the supplied tensor. Full-cover inference applies the same mask at origin
`(0, 0)`. Patch and full-cover outputs at patch seams need not match.

Future encoding and decoding must use the same fixed reference set, cover coordinates,
checkpoint and inference environment. Reference values must stay unchanged.
Changing only target values leaves both input channels exactly identical. Before
reversible use, freeze a full-cover or explicitly tiled boundary protocol and verify
integer prediction equality and exact recovery in the actual embedding implementation.
