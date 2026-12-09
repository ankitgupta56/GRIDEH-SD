# Independent computational interest regions

The primary method recomputes 8×8 region assignments from unchanged
reference pixels using the frozen Day 3 fit. Global pixel-weighted region
area by supplied class, for all covers at the 0.10 BPP request:

| Class | LIA | MIA | HIA |
|---|---:|---:|---:|
| Glioma | 11.89% | 84.56% | 3.55% |
| Meningioma | 13.38% | 71.62% | 15.00% |
| Pituitary tumor | 10.92% | 75.43% | 13.65% |

The ignored region summary separately records area, eligible and safe
target counts, allocated bits, modified pixels and mean absolute and
squared distortion at 0.10 BPP. Only the explicit HIA-enabled ablation
allows HIA modification. These regions describe embedding interest and
are not anatomical or tumor segmentation.
