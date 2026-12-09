# Feature engineering

The training image cache stores native intensity, quality, spatial, spectral and
classical prediction diagnostics. Empty foreground and undefined constant-image
moments are represented as missing values. The quality flags use a three-IQR
fence and do not change the approved manifests. Foreground is the nonclinical
working definition intensity greater than 8.

Texture descriptors use 16-level symmetric normalized GLCMs, offsets at 1, 2 and
4 pixels, and angles 0°, 45°, 90° and 135°. The implementation uses contrast
`Σ (i−j)² P(i,j)`, dissimilarity `Σ |i−j| P(i,j)`, homogeneity
`Σ P(i,j)/(1+(i−j)²)`, angular second moment `Σ P²` and its square root (energy).
GLCM correlation uses covariance normalized by the marginal standard deviations.
Uniform LBP uses eight points at radius one. Sobel edge density uses magnitude ≥64
in native intensity-gradient units. Spatial adjacency is Pearson correlation
between the specified shifted arrays. Local variance uses 7- and 15-pixel windows.

Spectra use a DC-removed, unwindowed 2-D FFT at native dimensions. Power is squared
coefficient magnitude, normalized by total non-DC power. Radial bins use cycles per
pixel. Bands are below 0.10, 0.10–0.25, and at least 0.25 cycles/pixel. Spectral
entropy uses the normalized 32-bin radial energy distribution. Constant images
have zero non-DC power and receive zeros for these summaries.

Full-cover descriptors are offline only. Optional reference-only mean, standard
deviation and occupancy read only the invariant even-parity pixels. The training
model uses the fixed linear intensity scale instead of fitting a normalizer.
