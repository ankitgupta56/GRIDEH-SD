# Validation-controlled training

Each run initializes model parameters fresh with seed 42. AdamW uses weight decay
0.0001. Smooth L1 computes the mean over odd-parity interior targets, using
beta 0.025 in normalized intensity units. Gradients are clipped to a global norm
of 1. Validation and checkpoint selection use FP32 and integer-domain MAE.
The training step uses CUDA BF16 autocast. Nonfinite loss or gradients stop a run.

The default configuration uses 48×48 patches, batch size 64, up to 3,072 distinct
training images sampled each epoch, and one fixed patch for each of the 1,790
validation images. No test image enters the loaders. The single-process
DataLoader avoids Windows multiprocessing overhead and pins host tensors for GPU
transfer. Every epoch records realized patch and cumulative coverage counts.
Later comparison runs cache the fixed validation patches in bounded memory,
whereas the primary run decoded those same patches each epoch. Compare model
inference timings with the synchronized common benchmark instead of epoch time.

A short pilot precedes the primary experiment. The learning-rate comparison
uses a separate small budget and fixed validation data. The primary and local-only
baseline share the patch and epoch budgets. The scheduler reduces learning rate on
plateau and training stops after five epochs without a best-score improvement.
Different realized stopping epochs and parameter counts are comparison limitations.

Last and best checkpoints stay local and include the model, optimizer, scheduler,
experiment settings, epoch history, seed and frozen manifest fingerprints. Resume
requires unchanged configuration. The best checkpoint, never a tuned test result,
is the basis for further design.
