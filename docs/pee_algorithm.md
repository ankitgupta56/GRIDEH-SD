# Map-based prediction-error expansion

Let x be an original odd-parity interior pixel, p the invariant integer
prediction, and b a bit. With signed arithmetic, e = x − p and the marked
value is y = p + 2e + b. A selected target must satisfy its region threshold
and 0 ≤ p + 2e ≤ 254. This bound leaves room for both bit values.
The encoder never clips a marked value.

Unselected pixels use the identity mapping and have zero map entries, including
threshold failures, unsafe candidates, and unused positions. No histogram shifts
are performed. Selected entries are interpreted using b = (y − p) mod 2 and
x = p + floor((y − p) / 2). The floor and modulo rules apply to negative
errors. A selected entry can produce y = x and is still marked in the map.

```mermaid
flowchart TD
  A[Original uint8 cover and bytes] --> B[Compute fixed-reference prediction and region map]
  B --> C[Traverse enabled odd interior pixels]
  C --> D[Count threshold-qualified and range-safe candidates]
  D --> E{Payload fits?}
  E -->|No| F[Return capacity error]
  E -->|Yes| G[Expand mapped positions in a copy]
  G --> H[Write map and checked header into PNG]
```

```mermaid
flowchart TD
  A[Lossless stego PNG] --> B[Read and verify RDH PNG chunk]
  B --> C[Check protocol assets and rebuild invariant traversal]
  C --> D[Bound-decode map and invert marked entries]
  D --> E[Verify cover and payload checksums]
  E --> F[Return recovered uint8 pixels and bytes]
```

Canonical CNN inference is full-cover FP32 evaluation with the Day 2 fixed
reference mask and zero convolution padding. It clips predictions to [0,1],
scales by 255 and rounds half up. The classical paths use the four cardinal
reference pixels. The outside row and column on every edge are excluded.
