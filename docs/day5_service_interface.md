# Framework-neutral embedding services

Use the Python service in `grideh.payloads.service`. Construct Assets
with an installed predictor and region model. Construct Config with those
assets and an explicit embedding policy.

- estimate_text_capacity and estimate_image_capacity calculate feasibility
  for the exact typed envelope. Available pixel bytes are an upper bound.
  The returned success flag includes the PNG metadata limit.
- embed_text, embed_image and embed_report return numerical results and
  verified PNG bytes. Capacity failure returns an explicit error code and
  no PNG. Invalid input and unapproved reports raise typed exceptions.
- extract_text_and_recover, extract_image_and_recover and
  extract_report_and_recover return the recovered array, typed content and
  serialized envelope. They reject unexpected envelope types.
- inspect_stego_metadata returns a bounded parsed summary. It does not
  authenticate a sender or authorize disclosure of the class label.

Distortion and region statistics are directly usable by a future API.
The API should perform authorization, upload-size limits and sensitive
logging controls before invoking these functions. Synthetic reports
require a review step in the caller. Day 4 contains no FastAPI or frontend
implementation.
