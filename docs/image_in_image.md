# Image in image

Pass native uint8 L, RGB or RGBA pixel arrays. The service retains dimensions,
channel count, mode and every pixel value. It rejects unsupported modes,
dtypes and dimensions. No resize, crop, quantization or lossy conversion
occurs. External image metadata such as EXIF and original encoded file bytes
are outside the typed pixel schema. To carry exact arbitrary file bytes,
use the separate binary envelope.

Feasibility uses the actual losslessly encoded secret and its metadata. A
same-size secret may fit if it compresses sufficiently. This is not a general
same-size guarantee. An infeasible request reports required bytes, the
available pixel-slot estimate and a reason. The source cover is unchanged.
See the Day 4 results for the raw, compressed and same-size tests.

Of 384 image requests, 286 were accepted and recovered with exact shape,
uint8 dtype, channels and pixels. The other 98 requests were rejected.
The largest successful decoded secret had 262,144 raw bytes. The largest
successful complete image envelope had 16,485 bytes. These maxima can
refer to different cases. Across accepted requests, mean PSNR was 67.925
dB, SSIM 0.999663, and MSE 0.030220. Mean embedding and extraction were
13.95 ms and 28.97 ms.
