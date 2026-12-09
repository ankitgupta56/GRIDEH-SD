# Reviewed fictional report embedding

All reports begin with:

> SYNTHETIC AI-GENERATED REPORT — FOR RESEARCH DEMONSTRATION ONLY — NOT FOR CLINICAL USE.

Offline generation uses deterministic fictional templates when the timestamp
and scenario are supplied. Its recorded generation method is
offline_template. The output is not LLM-generated and has no diagnostic
interpretation of the cover, class label or any patient.

The optional Gemini adapter requires a configured model, an environment
credential and explicit external-call permission. It sends only an
enumerated synthetic pattern and a bounded sentence count. The supplied
dataset class, patient information, images and file paths are not sent.
No live Gemini call ran in these experiments. The adapter was tested with
a mock transport following the [Gemini generateContent API](https://ai.google.dev/api/generate-content).

Generation returns a reviewable report. An explicit approval binds a digest
to the reviewed content. Embedding rejects absent or mismatched approval.
Automated experiments use predetermined fictional fixtures marked approved
in the test runner. Exact extraction returns the same validated fields and
serialized bytes, along with the original cover pixels.

All 60 offline template requests were accepted and recovered exactly.
The maximum raw report size was 2,260 bytes and maximum serialized size
2,314 bytes. Across the report cases, mean PSNR was 67.188 dB, SSIM
0.999814, and MSE 0.016509. Mean embedding and extraction took 13.58 ms
and 28.71 ms.
