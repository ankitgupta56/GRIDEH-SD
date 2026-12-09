# Day 5 frontend performance

Vite production builds were measured before and after route and chart
splitting on the same workstation. Initial JavaScript includes the entry and
any module preload declared by the generated index.

| Metric | Baseline | Optimized |
|---|---:|---:|
| Entry JavaScript | 330.83 kB | 315.83 kB |
| Initial JavaScript including preloads | 834.48 kB | 315.83 kB |
| Initial JavaScript, gzip | 247.90 kB | 100.60 kB |
| Largest lazy JavaScript | 4,841.27 kB | 4,841.27 kB |
| Largest lazy JavaScript, gzip | 1,468.02 kB | 1,468.02 kB |
| Total build bytes | 5,694,732 | 5,702,556 |
| Observed build duration | 21.24 s | 18.14 s |

The initial transfer estimate fell by 62% uncompressed and 59% gzipped.
The optimized generated index requests only the entry script. The dashboard
and interactive tab load Recharts on demand, and the historical tab requests
at most 12 lazy thumbnails per page. The build duration is a single run
per version. Browser rendering latency was not benchmarked.

Vite still warns about the optional 4.84 MB Plotly chunk. It is fetched only
when the user opens the bounded 3D surface. The 2D fallback continues to
work when WebGL is unavailable.
