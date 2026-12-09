# Research limitations

- Research-use permission is owner-attested. Exact provenance, citation, and
  license terms remain independently unverified. Redistribution is prohibited.
- OCR is a local screening measure with limited language and recognition coverage.
  It cannot prove that arbitrary medical images lack identifying information.
- Exact and near-duplicate checks constrain observed image similarity. Patient
  identity, clinical independence and generalization remain unverified.
- MRI magnitudes are file intensities. Differences may reflect acquisition,
  processing, cropping, background, or other confounders.
- Exploratory inference uses similarity groups as an imperfect dependence proxy.
  Statistical testing and bootstrap intervals do not establish patient-level effects.
- Expensive texture and FFT descriptors use a deterministic training subset.
  Validation uses fixed patches and is distinct from full-cover or final testing.
- Canonical integer inference is verified on the local environment. Rounding
  near half-integer boundaries can differ across backends or execution shapes.
- Provisional expansion statistics exclude overhead and cannot establish net
  payload capacity, exact cover recovery, or exact payload recovery.
