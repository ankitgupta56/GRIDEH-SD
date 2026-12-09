"""Execute the pilot, main experiment, controlled tuning, and local baseline."""

import json
import subprocess
import sys
from pathlib import Path

import yaml


def main():
    config = yaml.safe_load(Path("configs/day2.yaml").read_text(encoding="utf-8"))["training"]
    results = Path("artifacts/results/day2")

    def run(name, epochs, budget, validation, lr, variant="dual"):
        result = results / name / "result.json"
        if result.is_file():
            return json.loads(result.read_text())
        command = [
            sys.executable,
            "-m",
            "scripts.train_predictor",
            "--run",
            name,
            "--variant",
            variant,
            "--epochs",
            str(epochs),
            "--budget",
            str(budget),
            "--validation",
            str(validation),
            "--lr",
            str(lr),
            "--patch",
            str(config["patch"]),
            "--batch",
            str(config["batch"]),
            "--width",
            str(config["width"]),
        ]
        if (Path("artifacts/checkpoints/day2") / name / "last.pt").is_file():
            command.append("--resume")
        subprocess.run(command, check=True)
        return json.loads(result.read_text())

    pilot = run(
        "dual-pilot",
        1,
        config["pilot_training_patches"],
        config["pilot_validation_patches"],
        config["learning_rate"],
    )
    estimate = pilot["total_epoch_seconds"] * (
        (config["budget"] + config["validation"])
        / (config["pilot_training_patches"] + config["pilot_validation_patches"])
    )
    print(
        f"Pilot measured {pilot['total_epoch_seconds']:.2f}s per epoch; "
        f"linear primary estimate {estimate:.1f}s per epoch",
        flush=True,
    )
    run(
        "dual-main",
        config["primary_epochs"],
        config["budget"],
        config["validation"],
        config["learning_rate"],
    )
    tuning = []
    for index, lr in enumerate(config["tuning_learning_rates"], 1):
        name = f"tune-{index}"
        result = run(name, config["tuning_epochs"], 1024, config["validation"], lr)
        tuning.append(
            {
                "run": name,
                "lr": lr,
                "epochs": result["epochs"],
                "mae": result["metrics"]["cnn"]["mae"],
                "seconds": result["total_epoch_seconds"],
                "gpu_bytes": result["peak_gpu_bytes"],
            }
        )
    (results / "tuning.json").write_text(json.dumps(tuning, indent=2))
    run(
        "local-baseline",
        config["baseline_epochs"],
        config["budget"],
        config["validation"],
        config["learning_rate"],
        variant="local",
    )
    run(
        "context-ablation",
        config["context_ablation_epochs"],
        config["budget"],
        config["validation"],
        config["learning_rate"],
        variant="context",
    )


if __name__ == "__main__":
    main()
