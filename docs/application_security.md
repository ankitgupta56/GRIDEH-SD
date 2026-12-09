# Application security boundary

Local research mode is intended for loopback use by one authorized operator.
The service has no production identity provider or TLS termination.
Do not expose local research mode to a network.

Requests are bounded before multipart parsing. Individual PNG files are
limited to 4 MiB and native sides to 1,024 pixels. The API checks IHDR, mode,
bit depth, frame count and PNG decoding. GRDH and GRPL handle bounded map
and payload decompression. Upload filenames never become filesystem paths.
Known model assets must match the recorded identity.

Mutations enforce a browser-origin allowlist, rate and request limits,
and two processing slots. Session cookies are signed, HTTP-only and
SameSite Strict. Report approvals and artifact IDs are server-managed,
session-scoped and expire after ten minutes. Private upload and download
content is held temporarily in bounded process memory. Request timeouts
do not interrupt a running inference; its slot remains occupied until it ends.

No raw dataset images, fitted assets, private outputs, browser traces or
credentials are published. The external report adapter is opt-in and
receives only enumerated fictional scenario fields. Checksums are
integrity checks and do not provide authentication or encryption.

The historical gallery resolves only allowlisted identifiers, checks resolved
path containment and SHA-256, and withholds local-only items from demo listings
and direct requests. Medical panels and the older HTML gallery are withheld
from both profiles. Figure metadata and downloads use the API; artifact
directories are never mounted directly.
