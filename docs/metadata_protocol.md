# GRDH PNG metadata version 1

The grayscale stego PNG carries per-image recovery information in the
uncompressed GRIDEH-RDH tEXt chunk. The chunk is the bootstrap and consumes
zero pixel slots. The decoder requires matching installed predictor and region
assets. It uses no per-image sidecar. Metadata stripping, lossy transformation
and re-encoding without the chunk are unsupported.

The text value is standard Base64 for these bytes, in order:

1. ASCII GRDH and version byte 1.
2. Two-byte unsigned big-endian JSON length.
3. Compact UTF-8 JSON containing geometry, predictor and region identities,
   class and policy labels, thresholds, payload type and byte count, map extent,
   raw and compressed map lengths, and cover and payload SHA-256 checks.
4. Zlib-compressed map bytes.
5. SHA-256 of all preceding binary bytes.

Map bits run most significant bit first. The traversal prefix ends at the last
marked entry. A set bit means that position carries a payload bit. Padding is
zero. The decoder rejects stream tails, expansion beyond the declared bound,
invalid padding, and inconsistent map population. The cover is limited to
16 million pixels and the Base64 value to 3 million characters.

Checksums detect accidental corruption and incompatible reconstruction. They
provide neither confidentiality nor authentication. The metadata contains
per-image hashes and class labels, so real stego files stay private.
