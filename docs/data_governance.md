# Dataset governance

The project owner attests that they checked the Kaggle dataset's research-use permission,
licensing, privacy and academic publication terms, and applicable split conditions. The
owner authorizes local research use. The original provider, Kaggle URL, license name, citation
and original provenance remain independently unverified. Preserve any applicable benchmark
restrictions if more specific documentation becomes available. The project prohibits
redistribution.

The owner approved one sampled grayscale PNG for the public demo on 26 December
2026. This exception covers only `backend/public_mri.png`. The selected slice
passed a Windows OCR text check and visual review, and has no PNG metadata
reported by the image decoder. The rest of the dataset remains local.

The raw directory is read-only input. Keep all images, image-level hashes, inventories,
exclusions, similarity pairs, screening flags and split manifests local. Public documentation
may use aggregate statistics.

The offline Windows en-US OCR screen reads one representative of each decoded-pixel group
at original resolution. It records only a group hash and flag. Any recognized alphanumeric
text triggers group quarantine. Identifier-related terms and ISO-like dates trigger a stop
for local review. This screen can miss faint, cropped, small or non-English markings and
may flag ordinary orientation or scanner annotations. Reassess newly discovered privacy
concerns before further research use. Patient-level independence is not verifiable.
