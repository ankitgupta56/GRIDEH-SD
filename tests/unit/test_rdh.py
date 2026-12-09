import numpy as np
import pytest
from PIL import Image

from grideh.preprocessing.checkerboard import checkerboard
from grideh.rdh.codec import (
    CapacityError,
    Policy,
    decode_header,
    decode_map,
    embed,
    expand,
    invert,
    policy_for,
    prepare,
    recover_png,
)
from grideh.rdh.predictor_adapter import CanonicalPredictor
from grideh.rdh.regions import RegionModel, region_features

REGION = RegionModel(8, [0, 0, 0], [1, 1, 1], [[0, 0, 0], [5, 5, 0], [30, 30, 0]])


def test_all_scalar_values_and_bits():
    x, p, b = np.ogrid[:256, :256, :2]
    result = expand(x, p, b)
    safe = (result >= 0) & (result <= 255)
    original, bit = invert(result, p)
    assert np.array_equal(original[safe], np.broadcast_to(x, result.shape)[safe])
    assert np.array_equal(bit[safe], np.broadcast_to(b, result.shape)[safe])


@pytest.mark.parametrize("kind", range(11))
def test_png_roundtrip_and_atomic_rejection(tmp_path, kind):
    rng = np.random.default_rng(kind)
    y, x = np.indices((49, 53))
    variants = [
        0 * x,
        0 * x + 255,
        0 * x + 128,
        x,
        y,
        255 * ((x + y) % 2),
        rng.integers(0, 256, x.shape),
        215 * (x == 25),
        255 - 215 * (y == 25),
        220 * (x > 25),
        (x * y) % 256,
    ]
    cover = variants[kind].astype(np.uint8)
    before = cover.copy()
    predictor = CanonicalPredictor("median")
    prepared = prepare(cover, predictor, REGION)
    policy = policy_for("class", "not a medical label", 8)
    assert policy.label == "unknown"
    _, _, capacity = prepared.capacity(policy)
    maximum = capacity["guaranteed_payload_bytes"]
    attempted = {b"", b"\x00", b"\xff", b"\xaa", b"\x00\xff\xf3", rng.bytes(maximum)}
    for payload in attempted:
        path = tmp_path / "stego.png"
        if len(payload) > maximum:
            with pytest.raises(CapacityError):
                embed(prepared, payload, policy)
            continue
        encoded = embed(prepared, payload, policy)
        encoded.save_png(path)
        restored, recovered = recover_png(path, predictor, REGION)
        assert recovered == payload
        assert restored.dtype == np.uint8 and restored.shape == cover.shape
        assert np.array_equal(restored, before)
        invariant = checkerboard(cover.shape) | (prepared.regions == 2)
        assert np.array_equal(encoded.pixels[invariant], cover[invariant])
        assert np.array_equal(REGION.classify(encoded.pixels), prepared.regions)
        assert np.array_equal(predictor(encoded.pixels), prepared.prediction)
    with pytest.raises(CapacityError):
        embed(prepared, bytes(maximum + 1), policy)
    assert np.array_equal(cover, before)


def test_partial_regions_and_invariance():
    cover = np.arange(35, dtype=np.uint8).reshape(5, 7)
    changed = cover.copy()
    changed[~checkerboard(cover.shape)] ^= 255
    first, shape = region_features(cover, 4)
    second, _ = region_features(changed, 4)
    assert shape == (2, 2)
    assert np.array_equal(first, second)
    assert np.array_equal(REGION.classify(cover), REGION.classify(changed))
    tiny = prepare(cover[:1, :1], CanonicalPredictor("mean"), REGION)
    assert tiny.capacity(Policy("region", "unknown", (-1, -1, -1)))[2]["safe_bits"] == 0


def test_invalid_metadata_corruption_wrong_predictor_and_bounded_map(tmp_path):
    import zlib

    from PIL import PngImagePlugin

    from grideh.rdh.codec import KEY

    cover = np.full((30, 30), 80, dtype=np.uint8)
    predictor = CanonicalPredictor("median")
    result = embed(prepare(cover, predictor, REGION), b"abc", policy_for("uniform"))
    path = tmp_path / "stego.png"
    result.save_png(path)
    with pytest.raises(ValueError, match="assets"):
        recover_png(path, CanonicalPredictor("mean"), REGION)
    with pytest.raises(ValueError):
        decode_header(result.metadata[:-7])
    with pytest.raises(ValueError, match="oversized"):
        decode_map(zlib.compress(bytes(2000)), 8, 1)
    result.pixels[0, 0] ^= 1
    info = PngImagePlugin.PngInfo()
    info.add_text(KEY, result.metadata)
    Image.fromarray(result.pixels).save(path, pnginfo=info)
    with pytest.raises(ValueError, match="integrity"):
        recover_png(path, predictor, REGION)


def test_validation_resume_keeps_verified_cases(tmp_path, monkeypatch):
    from pandas.testing import assert_frame_equal

    from scripts import run_rdh_validation as runner

    class SyntheticDataset:
        loads = 0

        def load(self, _):
            self.loads += 1
            return np.full((40, 46), 80, dtype=np.uint8)

    monkeypatch.setattr(runner, "ROOT", tmp_path)
    predictor = CanonicalPredictor("median")
    predictors = {name: predictor for name in ("median", "local", "dual")}
    thresholds = {method: 3 for method in runner.METHODS.values()}
    dataset = SyntheticDataset()
    rows = [{"path": "synthetic", "label": "Glioma"}]
    first, regions = runner.evaluate(dataset, rows, REGION, predictors, thresholds, [0.01])
    second, rerun_regions = runner.evaluate(dataset, rows, REGION, predictors, thresholds, [0.01])
    assert dataset.loads == 1
    assert len(first) == 10 and first.exact.all()
    assert_frame_equal(first, second)
    assert_frame_equal(regions, rerun_regions)
