# Branch ablation

The first eight epochs of each fresh run used the same seed, 3,072 training
patches per epoch, 48×48 patch geometry, and the same fixed validation targets.
Each model includes the cardinal reference mean skip. The ablation changes the
learned branch and its fusion input.

| Learned architecture | Parameters | Epoch-8 integer MAE | Best MAE within first 8 epochs |
|---|---:|---:|---:|
| Local only | 1,705 | 1.12848 | 1.11843 |
| Context only | 1,705 | 1.17776 | 1.17776 |
| Dual branch | 3,385 | 1.11171 | 1.11171 |

The context run completed eight epochs in 102.61 seconds. The main and local
models also trained for 20 epochs. With that longer budget, the local-only best
MAE was 0.91718 and the dual best was 0.93665. The early dual advantage did not
persist. The context branch was not trained for the extended budget.

The parameter counts, branch receptive fields and validation caching differ.
One seed and one dataset are insufficient to attribute performance differences
uniquely to multi-scale context. Additional patch, fusion, loss and seed
ablations remain deferred.
