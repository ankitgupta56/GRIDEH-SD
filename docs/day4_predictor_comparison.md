# Independent matched predictor comparison

These results are from the predetermined 36-cover cohort, with 12 covers per
class and distinct similarity groups. All shown requests at 0.10 user BPP
were accepted. Each method received the same content bytes on a given cover.
Mean capacity is user BPP at the measured byte limit after envelope overhead.

| Method | Mean capacity BPP | PSNR (dB) | SSIM | MSE | Metadata (bytes) |
|---|---:|---:|---:|---:|---:|
| A · Median uniform | 0.406285 | 59.976 | 0.999074 | 0.066388 | 2,737 |
| B · Local uniform | 0.418252 | 59.710 | 0.999048 | 0.071003 | 2,168 |
| C · Dual uniform | 0.417453 | 59.423 | 0.999001 | 0.076034 | 2,194 |
| D · Median region-aware | 0.406563 | 59.922 | 0.999062 | 0.067377 | 2,686 |
| E · Local region-aware | 0.418689 | 59.623 | 0.999031 | 0.072839 | 2,116 |
| F · Dual region-aware | 0.417905 | 59.337 | 0.998983 | 0.077956 | 2,139 |
| G · Local class-aware | 0.426809 | 59.324 | 0.998987 | 0.080431 | 1,663 |
| H · Dual class-aware | 0.426409 | 59.032 | 0.998937 | 0.086080 | 1,682 |
| I · Local region-aware, HIA enabled | 0.457809 | 59.623 | 0.999031 | 0.072839 | 2,115 |

Median uniform had the lowest distortion at this matched rate. The local
class-aware method had the highest mean capacity of the HIA-protected
methods, with higher distortion. The local CNN exceeded dual capacity
and yielded lower distortion under each matched policy. This was an
evaluation of frozen methods. It did not select a new primary candidate.
