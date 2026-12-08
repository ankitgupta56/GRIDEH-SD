# Local dataset integrity audit

From the project root, run `.\.venv\Scripts\python.exe -m scripts.audit_dataset` against
the configured local raw directory. The command reads one image at a time. It validates
PNG structure and decodes the full image with Pillow. The inventory records dimensions,
format, mode, PNG header bit depth and the presence of decoder metadata.

- Byte hashes use SHA-256 over the original file.
- Pixel hashes use SHA-256 over decoded mode, dimensions and samples. Palette images and
  grayscale or RGB images with a transparency key are expanded to RGBA for hashing.
  Storage modes otherwise remain distinct, so some visually identical images may hash
  differently. A matching pixel hash can span distinct file encodings.
- Perceptual hashes are local diagnostics. No similarity threshold, near-duplicate
  candidate search, or grouping has been applied.
- The first folder below a historical partition, or the first folder under the raw
  root, supplies the provisional class label. Folder names are not patient identifiers.

The command writes a private inventory and exception list under `data/interim/` and
aggregate diagnostics under `artifacts/results/`. Keep the outputs local. The exception
list includes unsupported file types as well as invalid images.

The local text files were empty. Source, citation, license, research-use permission,
official benchmark rules, and patient identifiers remain unverified. The presence of
decoder metadata does not establish identity or provenance. The audit did not screen
images for burned-in identifying annotations. Use authorization and an appropriate
privacy review are prerequisites for research use. Never redistribute this dataset.
