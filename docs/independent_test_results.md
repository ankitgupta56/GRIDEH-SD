# Independent held-out results

The frozen primary method evaluated all 1,789 approved test covers and
all 1,789 established similarity groups. Coverage was 615 Glioma, 582
Meningioma and 592 Pituitary tumor images. The matched cohort contained
36 covers, twelve per class, and retained all nine frozen method definitions.

Across both cohorts, 19,032 of 20,482 requests were accepted and recovered
exactly. The remaining 1,450 were capacity rejections. Accepted requests
had zero recovered pixel mismatches and zero payload bit errors. Only
the predeclared HIA-enabled ablation could modify HIA.

## Primary method by requested user rate

Each row attempted 1,789 covers. Quality and realized rates are means
conditional on acceptance. Maximum is envelope-adjusted whole-byte capacity.

| Requested BPP | Accepted | Realized user BPP | PSNR (dB) | SSIM | MSE | Metadata BPP |
|---|---:|---:|---:|---:|---:|---:|
| 0.01 | 1,788 | 0.009981 | 69.995 | 0.999897 | 0.006625 | 0.026292 |
| 0.025 | 1,788 | 0.024994 | 66.110 | 0.999742 | 0.016201 | 0.033914 |
| 0.05 | 1,788 | 0.049989 | 63.051 | 0.999487 | 0.032766 | 0.048146 |
| 0.10 | 1,777 | 0.099978 | 59.933 | 0.999010 | 0.067063 | 0.080863 |
| 0.15 | 1,736 | 0.149992 | 58.118 | 0.998572 | 0.101665 | 0.113045 |
| 0.20 | 1,645 | 0.199981 | 56.871 | 0.998138 | 0.135188 | 0.134665 |
| 0.25 | 1,512 | 0.249999 | 55.907 | 0.997756 | 0.168680 | 0.148622 |
| 0.30 | 1,468 | 0.299989 | 55.121 | 0.997340 | 0.202083 | 0.168259 |
| 0.40 | 1,308 | 0.399992 | 53.947 | 0.996474 | 0.264434 | 0.194755 |
| Maximum | 1,789 | 0.400712 | 54.007 | 0.996452 | 0.269359 | 0.243988 |

Primary capacity ranged from 0.00354 to 0.49560 user BPP, with median
0.42960. At requested 0.10 BPP, accepted files averaged 2,741 bytes of PNG
recovery metadata and 9,933 bytes of actual file growth. Mean embed and
cached-invariant PNG decode/recovery times were 15.68 and 9.86 ms.
The evaluation took 827.29 seconds, with about 1.26 GiB process peak
working set and 109.37 MiB peak PyTorch GPU allocation.

Recovered-cover MSE is zero and recovered-cover PSNR is infinite. The
table reports original-to-stego distortion. No source encoded PNG bytes
were claimed recovered. See the separate
[matched predictor comparison](day4_predictor_comparison.md).
