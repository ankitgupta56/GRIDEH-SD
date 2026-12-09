"""Write ignored local visual examples for qualitative review."""

import argparse
from pathlib import Path

import cv2
import matplotlib
import numpy as np
import pandas as pd
import torch

from grideh.data.day2 import Day2Dataset
from grideh.features.day2 import classical_predictions
from grideh.models.predictor import Predictor, integer_prediction
from grideh.preprocessing.checkerboard import model_input
from scripts.train_predictor import Patches, loader

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def panel(path, images):
    fig, axes = plt.subplots(1, len(images), figsize=(3.5 * len(images), 3.6), squeeze=False)
    for axis, (title, image) in zip(axes[0], images, strict=True):
        axis.imshow(image, cmap="gray")
        axis.set(title=title)
        axis.axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=180)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--validation", action="store_true")
    options = parser.parse_args()
    dataset = Day2Dataset()
    output = Path("artifacts/figures/private_examples")
    output.mkdir(parents=True, exist_ok=True)
    if options.validation:
        checkpoint = torch.load(
            "artifacts/checkpoints/day2/dual-main/best.pt", map_location="cpu", weights_only=True
        )
        model = Predictor(checkpoint["config"]["width"], checkpoint["config"]["variant"])
        model.load_state_dict(checkpoint["model"])
        model.eval().cuda()
        torch.backends.cudnn.allow_tf32 = False
        torch.backends.cudnn.deterministic = True
        row = dataset.rows("validation")[0]
        image = dataset.load(row["path"])
        context = model_input(image)
        mask = context[1] == 0
        with torch.inference_mode():
            prediction = integer_prediction(model(torch.from_numpy(context[None]).cuda()))
        predicted = prediction[0].cpu().numpy()
        panel(
            output / "validation_residual.png",
            [
                ("Held-out validation cover", image),
                ("Reference context", context[0]),
                ("Predicted target", np.where(mask, predicted, 0)),
                (
                    "Absolute target residual",
                    np.where(mask, np.abs(image.astype(int) - predicted), 0),
                ),
            ],
        )
        cfg = checkpoint["config"]
        validation = Patches(dataset, "validation", cfg["patch"], cfg["validation"], 0)
        extremes = {"lowest": (float("inf"), None), "highest": (-1.0, None)}
        for features, samples, targets, _ in loader(validation, cfg["batch"]):
            with torch.inference_mode():
                estimates = integer_prediction(model(features.cuda())).cpu().numpy()
            for reference, sample, selected, estimate in zip(
                features.numpy(), samples.numpy(), targets.numpy(), estimates, strict=True
            ):
                differences = np.abs(sample.astype(np.int16) - estimate)
                mae = float(differences[selected].mean())
                examples = [
                    ("Target patch", np.where(selected, sample, 0)),
                    ("Reference context", reference[0]),
                    ("Predicted target", np.where(selected, estimate, 0)),
                    ("Absolute target error", np.where(selected, differences, 0)),
                ]
                if mae < extremes["lowest"][0]:
                    extremes["lowest"] = (mae, examples)
                if mae > extremes["highest"][0]:
                    extremes["highest"] = (mae, examples)
        for name, (_, images) in extremes.items():
            panel(output / f"validation_{name}_mae.png", images)
        return
    flags = pd.read_csv("artifacts/results/eda/quality_flags.csv")
    names = [key for key in flags if key.startswith("outlier_")]
    selection = flags.loc[flags[names].sum(axis=1).nlargest(3).index]
    for i, relative in enumerate(selection.path):
        image = dataset.load(relative)
        pixels = image.astype(np.float32)
        gradient = cv2.magnitude(cv2.Sobel(pixels, -1, 1, 0), cv2.Sobel(pixels, -1, 0, 1))
        variance = np.maximum(0, cv2.blur(pixels**2, (7, 7)) - cv2.blur(pixels, (7, 7)) ** 2)
        center, estimates = classical_predictions(image)
        prediction = estimates["mean"]
        error = center - prediction
        proposed = prediction + 2 * error
        target = np.indices(image[1:-1, 1:-1].shape).sum(axis=0) % 2 == 1
        error_map = np.zeros(target.shape, dtype=np.float32)
        error_map[target] = abs(error)
        safe_map = np.zeros(target.shape, dtype=np.float32)
        safe_map[target] = (abs(error) <= 3) & (proposed >= 0) & (proposed < 255)
        panel(
            output / f"training_flag_{i + 1}.png",
            [
                ("Flagged cover", image),
                ("Sobel magnitude", gradient),
                ("Local variance", variance),
                ("Absolute error", error_map),
                ("Hypothetical safe targets", safe_map),
            ],
        )


if __name__ == "__main__":
    main()
