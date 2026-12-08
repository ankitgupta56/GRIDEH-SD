"""Verify the INIT-03 environment without reading the dataset."""

import importlib
import sys

import psutil
import torch
import torchvision

REQUIRED_IMPORTS = (
    "numpy",
    "pandas",
    "scipy",
    "sklearn",
    "skimage",
    "cv2",
    "PIL",
    "matplotlib",
    "seaborn",
    "tqdm",
    "yaml",
    "imagehash",
    "psutil",
    "pytest",
    "pytest_cov",
    "ruff",
    "grideh",
)


def check_imports():
    for name in REQUIRED_IMPORTS:
        importlib.import_module(name)


def cuda_smoke_test():
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for the GPU smoke test")

    device = torch.device("cuda:0")
    values = torch.arange(4, dtype=torch.float32, device=device)
    total = (values * 2).sum()
    image = torch.ones((1, 1, 4, 4), device=device, requires_grad=True)
    kernel = torch.ones((1, 1, 3, 3), device=device, requires_grad=True)
    output = torch.nn.functional.conv2d(image, kernel)
    output.sum().backward()
    torch.cuda.synchronize(device)

    if total.device != device or total.item() != 12:
        raise RuntimeError("CUDA tensor computation returned an unexpected result")
    if output.device != device or output.shape != (1, 1, 2, 2):
        raise RuntimeError("CUDA convolution returned an unexpected device or shape")
    torch.testing.assert_close(output, torch.full_like(output, 9))
    if image.grad is None or kernel.grad is None:
        raise RuntimeError("CUDA convolution backward did not produce both gradients")
    overlap = torch.tensor([1, 2, 2, 1], device=device, dtype=image.dtype)
    torch.testing.assert_close(image.grad, torch.outer(overlap, overlap)[None, None])
    torch.testing.assert_close(kernel.grad, torch.full_like(kernel, 4))


def main():
    print(f"Interpreter: {sys.executable}")
    print(f"Python: {sys.version.split()[0]}")
    print(f"RAM visible to Windows: {psutil.virtual_memory().total / 2**30:.2f} GiB")
    print(f"PyTorch: {torch.__version__}")
    print(f"torchvision: {torchvision.__version__}")
    print(f"PyTorch CUDA runtime: {torch.version.cuda}")
    print(f"CUDA available: {torch.cuda.is_available()}")
    check_imports()
    print("Required imports: PASS")
    cuda_smoke_test()
    props = torch.cuda.get_device_properties(0)
    print(f"GPU: {props.name}, compute capability {props.major}.{props.minor}")
    print(f"GPU memory: {props.total_memory / 2**20:.0f} MiB")
    print("CUDA tensor and convolution forward/backward: PASS (synchronized)")


if __name__ == "__main__":
    main()
