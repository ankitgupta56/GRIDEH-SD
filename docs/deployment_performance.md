# Day 6 performance

The resumed Linux container was tested on Windows Docker Desktop with a
one-core limit and 512 MiB memory limit. Resume readiness, measured from
Compose invocation to a healthy API response, was 2.167 seconds in one
attempt. The application homepage returned in 24.39 ms in the local smoke
run. These measurements are distinct from a host waking from idle.

| Operation | Text | RGB image | Offline report |
|---|---:|---:|---:|
| Capacity, ms | 20.15 | 21.86 | 28.96 |
| Embedding, ms | 51.93 | 51.34 | 50.56 |
| Extraction, ms | 18.37 | 12.99 | 18.92 |

The image was 617,235,361 bytes according to Docker. The post-smoke
resource snapshot reported 70.77 MiB and 0.15% CPU. These snapshots do
not measure peak use or sustained throughput. The warm probe series and
three concurrent health probes are recorded in
`artifacts/results/day6/performance/observations.json`. Initial frontend
JavaScript is 315.83 kB before gzip.

The same procedural smoke test ran over public Render HTTPS. The homepage
response took 408.69 ms. Times below include network transit and are one
measurement per operation from the workstation.

| Hosted operation | Text | RGB image | Offline report |
|---|---:|---:|---:|
| Capacity, ms | 303.21 | 336.73 | 391.90 |
| Embedding, ms | 602.44 | 687.38 | 708.69 |
| Extraction, ms | 298.17 | 299.29 | 299.57 |

Hosted cold-start latency, CPU, and memory were not measured. Local Compose
readiness and resource snapshots characterize the local environment.
Five warm HTTPS health probes ranged from 282.97 to 819.24 ms, with a
median of 413.83 ms. A group of three concurrent health requests took
681.67 to 774.86 ms and all returned HTTP 200. Plain HTTP returned 301
and redirected to the HTTPS service.
See `artifacts/results/day6/deployment/public-smoke.json` and
`artifacts/results/day6/performance/hosted-observations.json`.
