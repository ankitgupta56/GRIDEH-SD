# Pixel predictor architecture

The model consumes tensors shaped `N × 2 × H × W`. The two channels carry masked
reference intensities and their mask. The output is `N × H × W` in normalized
intensity units. The network supports non-square and odd-sized shapes.

```text
Masked reference + mask
  ├─ local: 3×3 dilation 1 → ReLU → 3×3 dilation 1 → ReLU
  ├─ context: 3×3 dilation 2 → ReLU → 3×3 dilation 3 → ReLU
  └─ cardinal reference mean ──────────────────────────────────┐
     local + context → concatenate → 1×1 → ReLU → 1×1 residual ├─ prediction
                                                               ┘
```

The maximum branch receptive fields are 5×5 and 11×11. A fixed cross stencil
computes the available cardinal reference mean. Pointwise fusion learns a residual
around that local average. The local-only and context-only variants use the same
input, skip, output and loss conventions. Cardinal comparison targets stay inside
the patch, so all four neighbors are available.

Clip floating predictions to [0, 1], multiply by 255, and round half up with
`floor(value + 0.5)`. Canonical verification uses evaluation mode, FP32, fixed
CUDA hardware and library versions, deterministic cuDNN settings and TF32 disabled.
The test checks rounded integer equality after changing only target pixels and after
checkpoint reload. Same-machine evidence does not guarantee cross-device equality.
