# Application user manual

Open the local or synthetic-demo profile. Select a procedural sample or, in
local research mode, supply a native 8-bit grayscale PNG. The app does not
resize an uploaded cover. Choose the predictor and policy, keep HIA protection
on unless testing the explicit ablation, and check capacity before embedding.

- Text supports exact UTF-8 and optional lossless compression.
- Image secrets accept native uint8 L, RGB or RGBA PNGs in local mode. The demo
  supplies synthetic secrets. An arbitrary same-size image can exceed capacity.
- Reports are fictional. Generate, read, approve, then embed. Offline templates
  work without credentials. The optional provider needs consent.
- Download the original verified stego PNG to preserve its recovery chunk.
  The recovery page accepts uploaded stego in local mode or the same-session
  artifact in either profile. Original comparison is optional and is separate
  from embedded checksum consistency.
- The region analyzer shows computational LIA/MIA/HIA masks, grid, area and
  capacity. Hover over a block to inspect the reference-only features.

Artifact links expire. Download a result before closing or restarting the app.

In the [figure gallery](historical_gallery.md), filter historical figures by
day or category and search by title or identifier. Use the figure viewer for
fullscreen, previous and next navigation, and PNG downloads. The interactive
tab offers PNG and CSV exports. [Gemini setup](gemini_setup.md) covers the
optional provider configuration for local use.
