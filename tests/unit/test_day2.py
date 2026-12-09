import numpy as np
import pandas as pd
import pytest
import torch
from PIL import Image
from threadpoolctl import threadpool_limits

from grideh.data import day2
from grideh.data.day2 import Day2Dataset, safe_path
from grideh.features.day2 import (
    classical_predictions,
    image_features,
    spectral_features,
    texture_features,
)
from grideh.models.predictor import Predictor, integer_prediction
from grideh.preprocessing.checkerboard import checkerboard, model_input, patch, reference_statistics
from scripts.run_clustering import FEATURES, fit_clusters
from scripts.train_predictor import masked_loss


def test_day2_access_guards(tmp_path):
    dataset = Day2Dataset.__new__(Day2Dataset)
    dataset._allowed_paths = {}
    with pytest.raises(PermissionError):
        dataset.rows("test")
    with pytest.raises(PermissionError):
        dataset.path("held-out.png")
    for path in ("../escape.png", "D:/escape.png", "x\\y.png"):
        with pytest.raises(ValueError):
            safe_path(tmp_path, path)


def test_constant_features_and_errors():
    image = np.full((16, 16), 80, dtype=np.uint8)
    stats, hist, foreground = image_features(image)
    assert stats["mean"] == 80 and stats["variance"] == 0
    assert stats["skewness"] is None and stats["entropy"] == 0
    assert hist[80] == foreground[80] == 256
    spectral, radial = spectral_features(image)
    assert not any(spectral.values()) and not radial.any()
    target, predictors = classical_predictions(image)
    assert target.size == 98 and all(np.array_equal(target, p) for p in predictors.values())
    texture = texture_features(image)
    assert texture["glcm_contrast"] == 0 and texture["edge_density"] == 0


def test_frozen_manifest_and_integrity(tmp_path, monkeypatch):
    for relative in ("configs", "data/raw/source", "data/interim", "data/splits"):
        (tmp_path / relative).mkdir(parents=True)
    (tmp_path / "configs/base.yaml").write_text("dataset: {raw_dir: data/raw/source}")
    audit = ["path,status,label,file_hash,pixel_hash"]
    fingerprints = {}
    for index, split in enumerate(("train", "validation", "test")):
        image = tmp_path / "data/raw/source" / f"{split}.png"
        Image.new("L", (7, 7), color=index).save(image)
        manifest = tmp_path / "data/splits" / f"{split}.csv"
        manifest.write_text(f"path,label,group\n{split}.png,A,{split}\n")
        fingerprints[split] = day2.digest(manifest)
        audit.append(f"{split}.png,valid,A,{day2.digest(image)},{split}")
    (tmp_path / "data/interim/image_inventory.csv").write_text("\n".join(audit))
    monkeypatch.setattr(day2, "EXPECTED", fingerprints)
    approved = Day2Dataset(tmp_path)
    approved.verify_bytes()
    pixels = approved.load("train.png")
    assert pixels.dtype == np.uint8 and not pixels.flags.writeable
    with pytest.raises(PermissionError):
        approved.load("test.png")
    (tmp_path / "data/splits/test.csv").write_text("changed")
    with pytest.raises(ValueError, match="fingerprint"):
        Day2Dataset(tmp_path)


def test_global_parity_invariance_and_checkpoint(tmp_path):
    image = np.arange(81, dtype=np.uint8).reshape(9, 9)
    expected = checkerboard(image.shape)[1:8, 2:9]
    assert np.array_equal(expected, checkerboard((7, 7), (1, 2)))
    x, y, mask = patch(image, 7, 42)
    other = patch(image, 7, 42)
    assert all(np.array_equal(a, b) for a, b in zip((x, y, mask), other, strict=True))
    features = model_input(image)
    changed = image.copy()
    changed[features[1] == 0] ^= 255
    assert np.array_equal(reference_statistics(image), reference_statistics(changed))
    assert np.array_equal(features, model_input(changed))
    model = Predictor(width=4)
    optimizer = torch.optim.AdamW(model.parameters())
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer)
    prediction = model(torch.from_numpy(x[None]))
    assert prediction.shape == (1, 7, 7)
    loss = masked_loss(prediction, torch.from_numpy(y[None]), torch.from_numpy(mask[None]))
    loss.backward()
    optimizer.step()
    scheduler.step(float(loss.detach()))
    model.eval()
    original = torch.from_numpy(features[None])
    perturbed = torch.from_numpy(model_input(changed)[None])
    before = integer_prediction(model(original))
    assert torch.equal(before, integer_prediction(model(perturbed)))
    path = tmp_path / "synthetic.pt"
    torch.save(
        {
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "scheduler": scheduler.state_dict(),
        },
        path,
    )
    saved = torch.load(path, weights_only=True)
    clone = Predictor(width=4).eval()
    clone.load_state_dict(saved["model"])
    resumed = torch.optim.AdamW(clone.parameters())
    resumed.load_state_dict(saved["optimizer"])
    resumed_scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(resumed)
    resumed_scheduler.load_state_dict(saved["scheduler"])
    assert torch.equal(before, integer_prediction(clone(original)))
    assert resumed.state and resumed_scheduler.last_epoch == 1
    assert integer_prediction(torch.tensor([-1.0, 0.5, 2.0])).tolist() == [0, 128, 255]


def test_clustering_seed_and_training_scaler():
    rng = np.random.default_rng(42)
    frame = pd.DataFrame(
        np.vstack([rng.normal(center, 0.4, (30, len(FEATURES))) for center in (0, 5, 10)]),
        columns=list(FEATURES),
    )
    with threadpool_limits(limits=1):
        fitted, transformed, first, model = fit_clusters(frame)
        _, _, second, rerun = fit_clusters(frame)
    assert np.allclose(transformed.mean(axis=0), 0)
    shifted = fitted.transform(frame + 100)
    assert np.all(shifted.mean(axis=0) > 1)
    assert first == second
    assert np.array_equal(model.labels_, rerun.labels_)
