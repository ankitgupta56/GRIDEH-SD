# Correctness argument

The traversal includes only odd checkerboard parity interior pixels in enabled
regions. The encoder copies the whole cover and writes only the mapped subset.
Even reference pixels and disabled HIA values are therefore invariant. Predictions
and region features depend only on those reference values and fixed installed
assets. They yield identical integers and labels in the canonical numerical
environment. Stable region ordering and raster order recreate the geometry at
decode time, without comparing stego errors to thresholds.

The bootstrap is the PNG text chunk. A header checksum, asset fingerprints,
extent, payload length, and a losslessly encoded map identify the mapped subset.
Outside the map the inverse is identity. On a marked pixel, the expanded integer
error is 2e+b. The unique quotient and remainder on division by two recover e
and b, including negative errors. Recovered pixel values follow from x = p+e.
Map population and payload size must agree. Cover and payload checksums reject
corrupted or incompatible results before return.

The argument assumes lossless preservation of pixel values and required
PNG metadata, plus deterministic installed assets. It covers pixel arrays
and payload bytes. It does not cover original PNG file bytes, adversarial
forgery, or general cross-platform floating-point reproducibility.
