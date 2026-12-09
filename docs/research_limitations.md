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

Day 3 measures exact pixel and byte-payload recovery on synthetic covers and a
small development validation subset. Its LIA/MIA/HIA regions are computational.
Per-image recovery metadata is inside the lossless PNG and its storage overhead
can be substantial. The format requires matching globally installed model and
region assets. It does not preserve the source PNG encoding, tolerate metadata
stripping or lossy changes, or provide encryption or authentication. Full-model
prediction reproducibility is tied to the controlled device and software.

Day 4 typed image recovery preserves supported decoded native uint8 pixels
and mode metadata. It does not reconstruct arbitrary EXIF or the original
encoded file. Large or high-entropy secrets can exceed capacity, including
the same-size native MRI attempts in the development experiment. Offline
reports are fictional templates, with no live external AI generation in
the reported results. Test cohort comparison results do not authorize
reselecting the frozen primary method.
