# GRPL typed payload envelope

GRPL v1 is nested inside the existing GRDH PNG v1 binary channel. It does
not modify checkerboard prediction, region traversal or recovery mapping.
Day 3 binary payloads remain recoverable using the original binary API.

| Field | Encoding |
|---|---|
| Magic | Four ASCII bytes, GRPL |
| Version, type, compression, reserved | One unsigned byte each |
| Metadata length, original length, stored length | Three unsigned 32-bit big-endian integers |
| Metadata | Compact UTF-8 JSON |
| Content | Original bytes, or a single zlib stream when it saves bytes |
| Integrity | SHA-256 of header, metadata and stored bytes |

Type identifiers are binary 0, strict UTF-8 text 1, image pixels 2 and structured
report 3. Compression identifiers are 0 for raw and 1 for zlib. Image metadata
contains mode, shape and uint8 dtype. Content uses C-order pixel bytes. Remaining
types use an empty metadata object. The outer GRDH channel embeds bytes most
significant bit first.

Maximum raw and stored content is 16 MiB. Metadata is at most 1,024 bytes.
Image sides are at most 8,192 and the product must agree exactly with the
validated byte count. The decoder rejects unsupported version or flags,
trailing bytes, invalid UTF-8, inconsistent lengths, and zlib output beyond
the declared bound. No pickle or lossy encoding is used.

User BPP counts original content. Embedded BPP counts the complete envelope.
They differ under compression. PNG recovery metadata is measured as a separate
BPP. File growth is the actual marked file length minus the source file length.
The PNG encoder can change the compression of the pixel data as well.
