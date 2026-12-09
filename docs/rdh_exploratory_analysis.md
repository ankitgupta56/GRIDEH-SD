# Reversible embedding feasibility diagnostics

Only odd-parity interior pixels are candidate targets. Even-parity cardinal
neighbors supply classical mean, median and directional estimates. The directional
predictor averages the opposite pair with smaller disagreement, choosing the
vertical pair on ties. Signed prediction error is `e = x − prediction`.

For each threshold `t ∈ {0,1,2,3,4,5,8,10}`, an exploratory candidate satisfies
`|e| ≤ t`. Hypothetical expansion is `prediction + 2e + b` for bit `b ∈ {0,1}`.
A candidate counts as safe only when both possible expanded values fit [0,255].
Gross theoretical bits per pixel is safe candidate count divided by cover pixel count.
The risk fraction counts threshold-qualified but unsafe candidates divided by all
eligible target locations. No pixels were embedded. A net-capacity claim would
require invertible handling of overflow, maps, headers and payload metadata and
verified cover and payload recovery.

Shannon entropy uses `−Σ p log₂ p` over nonempty bins. MAE is mean absolute error,
MSE is mean squared error and RMSE is the square root of MSE. EDA per-image means
weight images equally. Validation error histograms and aggregate MAE weight each
evaluated target equally. These are different estimands.
