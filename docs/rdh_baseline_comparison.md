# Matched validation comparisons

The rows below use the same 24 covers and bytes for the requested 0.10 BPP.
All requests in this table were accepted. Capacity is mean measured whole-byte
maximum on the same covers, with per-image recovery overhead stored in PNG
metadata. Distortion concerns stego versus original pixels.

| ID | Predictor and policy | Mean maximum user BPP | Mean PSNR (dB) | Mean SSIM | Mean MSE | Mean PNG metadata bytes |
|---|---|---:|---:|---:|---:|---:|
| A | Median, uniform | 0.41276 | 59.738 | 0.99918 | 0.07008 | 2,904 |
| B | Local CNN, uniform | 0.43119 | 59.552 | 0.99917 | 0.07343 | 2,125 |
| C | Dual CNN, uniform | 0.42994 | 59.246 | 0.99912 | 0.07900 | 2,164 |
| D | Median, region-aware | 0.41333 | 59.606 | 0.99915 | 0.07292 | 2,842 |
| E | Local CNN, region-aware | 0.43184 | 59.406 | 0.99913 | 0.07685 | 2,056 |
| F | Dual CNN, region-aware | 0.43059 | 59.109 | 0.99909 | 0.08238 | 2,095 |
| G | Local CNN, class-aware | 0.43954 | 59.172 | 0.99908 | 0.08236 | 1,676 |
| H | Dual CNN, class-aware | 0.43879 | 58.862 | 0.99903 | 0.08850 | 1,707 |
| I | Local CNN, region-aware with HIA enabled | 0.46591 | 59.406 | 0.99913 | 0.07685 | 2,055 |

The uniform policies retain the same region-based HIA mask so that primary
comparisons hold protection constant. The primary base thresholds were 1, 3
and 4 for uniform, region and class-aware methods, respectively. Their
differences therefore measure the fitted policies as a whole, without
isolating the causal contribution of class awareness at one threshold.

Compared with median uniform, the local uniform and dual uniform had mean
paired MSE increases of 0.00335 and 0.00892. Descriptive 2,000-resample paired
bootstrap intervals over the 24 distinct similarity groups were
[0.00182,0.00493] and [0.00688,0.01101]. Selection and reporting share the
validation subset, so these are developmental uncertainty estimates.

Median uniform minimized matched-rate distortion. Local class-aware had the
largest protected mean capacity and lowest matched-rate metadata overhead,
with higher distortion. HIA-enabled ablation added capacity but modified HIA
in 20 of 48 accepted cases. Local outperformed dual in each matched full-cover
policy on average for capacity and distortion. This result does not establish
the same ranking on independent test data.
