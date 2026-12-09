# Saved-PNG validation results

The seeded validation sample consists of eight covers per class from distinct
similarity groups, with 22 covers at 512×512 and two at 614×614. Selection did
not remove cases with low capacity. The experiment used 0.01, 0.05, 0.10,
0.20, 0.30 and maximum feasible BPP for the primary methods. The HIA-enabled
ablation used 0.10 and maximum BPP. The policy probe evaluated 1,134 cases on
six of these same validation images. There is no independent Day 3 test result.

Of 1,200 validation requests, 1,176 (98.00%) were accepted and 24 were rejected
before embedding. For each of the eight primary methods, one request at 0.20
BPP and two at 0.30 BPP were above capacity. All accepted cases recovered the
exact original pixels and exact payload bytes after PNG save and reopen.
Pixel mismatches and payload bit errors were zero. Recovered MSE was zero,
SSIM was one, and PSNR is infinite by definition. All reference pixels were
preserved, as were HIA pixels in all 1,128 accepted HIA-protected cases.

| Supplied class | LIA (%) | MIA (%) | HIA (%) |
|---|---:|---:|---:|
| Glioma | 11.43 | 85.26 | 3.31 |
| Meningioma | 8.96 | 77.86 | 13.18 |
| Pituitary tumor | 5.23 | 86.77 | 8.00 |
| Overall | 8.64 | 83.36 | 7.99 |

The local CNN's full-cover region MAE was 0.1494, 0.4258 and 2.2486 for LIA,
MIA and HIA. For selected median uniform at 0.10 BPP, mean region absolute
distortion was 0.0512, 0.0575 and 0, and mean embedded bits per region were
4,977, 22,189 and zero. Its cover-level maximum capacity ranged from 0.1582
to 0.4958 BPP. At mean realized 0.09998 user BPP, the mean metadata cost
was 2,904 bytes (0.08715 bits per cover pixel). Mean raw and compressed
bitmap sizes were 3,789 and 1,622 bytes. Mean embed time was 9.93 ms
after preparing predictions and regions, and mean PNG-open/extract/recovery
time was 40.57 ms. The experiment took 180.10 seconds with approximately
1.20 GiB peak working set and 108.66 MiB peak GPU tensor allocation.
