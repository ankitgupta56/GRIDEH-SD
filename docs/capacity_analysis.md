# RDH capacity accounting

The gross candidate count includes targets with absolute prediction error
within threshold before range checking. Safe bits additionally require both
bit values to fit. Guaranteed whole-byte user capacity is floor(safe bits / 8)
under the protocol limits. Oversized requests fail before a marked copy is
created. The encoder internally inverse-checks successful results.

Net user BPP is payload bits divided by cover pixels. It equals gross
pixel-domain embedded BPP because all bits placed in pixels carry user payload.
Recovery metadata uses a PNG ancillary chunk. Its storage includes Base64,
keyword, NUL separator, and the 12-byte chunk framing. The map's raw and zlib
sizes are reported, and bootstrap pixel overhead is zero. Add metadata bits
per pixel to the pixel-domain BPP to account for both storage channels.
The experiment does not measure a fully pixel-domain metadata format.
