"""Lightweight, shape-preserving fixed-reference predictor."""

import torch
from torch import nn
from torch.nn import functional as F


class Predictor(nn.Module):
    def __init__(self, width=12, variant="dual"):
        super().__init__()
        if variant not in ("dual", "local", "context"):
            raise ValueError("Unknown predictor variant")
        self.local = (
            nn.Sequential(
                nn.Conv2d(2, width, 3, padding=1),
                nn.ReLU(),
                nn.Conv2d(width, width, 3, padding=1),
                nn.ReLU(),
            )
            if variant != "context"
            else None
        )
        self.context = (
            nn.Sequential(
                nn.Conv2d(2, width, 3, padding=2, dilation=2),
                nn.ReLU(),
                nn.Conv2d(width, width, 3, padding=3, dilation=3),
                nn.ReLU(),
            )
            if variant != "local"
            else None
        )
        self.fusion = nn.Sequential(
            nn.Conv2d(width * (2 if variant == "dual" else 1), width, 1),
            nn.ReLU(),
            nn.Conv2d(width, 1, 1),
        )
        stencil = torch.tensor([[0, 1, 0], [1, 0, 1], [0, 1, 0]], dtype=torch.float32)
        self.register_buffer("stencil", stencil.reshape(1, 1, 3, 3))

    def forward(self, reference):
        signal, mask = reference[:, :1], reference[:, 1:2]
        mean = F.conv2d(signal, self.stencil, padding=1) / F.conv2d(
            mask, self.stencil, padding=1
        ).clamp_min(1)
        branches = [
            module(reference) for module in (self.local, self.context) if module is not None
        ]
        return (mean + self.fusion(torch.cat(branches, dim=1))).squeeze(1)


def integer_prediction(values):
    """Round half up after clipping to the legal cover range."""
    return torch.floor(values.float().clamp(0, 1) * 255 + 0.5).to(torch.int16)
