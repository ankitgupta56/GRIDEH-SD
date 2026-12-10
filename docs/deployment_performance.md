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
JavaScript is 315.83 kB before gzip. Hosted measurements require the
actual Render service and remain pending.
