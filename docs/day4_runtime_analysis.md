# Timing protocol

The primary evaluation uses bounded cover-level threading for the
classical predictor. The secondary comparison runs sequentially on
the same 36 covers with the installed RTX 4050 Laptop GPU for CNN
predictions. Only one decoded cover and its invariant working state
are needed per worker. Per-cover completion files support restart.

Record region classification, prediction, capacity checking, embedding
and PNG decode plus inverse recovery separately. The exact marked PNG is
serialized and reopened in memory, so per-case timing excludes arbitrary
filesystem transfer overhead. Real private examples are written and
reopened from disk separately. Decode measurements reuse established
invariant predictions after checking reference pixels and therefore
exclude a fresh predictor pass. Day 3's decode timing used a different
measurement boundary and should not be directly compared.
