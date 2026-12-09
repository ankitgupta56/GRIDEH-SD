# Text in image

UTF-8 encoding preserves text exactly, including empty text, Hindi,
emoji, null characters, combining characters, and line endings. Text is not
normalized or truncated. Optional zlib compression is lossless and is selected
only when smaller than raw UTF-8. The envelope overhead means empty text still
requires capacity.

The service tests the requested serialized payload against the frozen pixel
policy and the recovery metadata size limit. After writing the PNG stream,
it reopens the stream and verifies the original text bytes and cover pixels.
Development experiments include 32–16,384 character ASCII fixtures, raw and
compressed repeated and random content, multilingual text and maximum-fit
uncompressed text per validation cover.

The six-cover development experiment attempted 252 requests. It accepted
238, all exactly recovered, and rejected 14 for capacity. The largest
successful raw UTF-8 content was 23,006 bytes in a 23,060-byte envelope.
Across accepted requests at different rates, mean PSNR was 70.587 dB,
SSIM 0.999619 and MSE 0.033325. Mean embedding and extraction were
14.12 ms and 28.73 ms. These conditional results mix payload sizes and
compression settings.
