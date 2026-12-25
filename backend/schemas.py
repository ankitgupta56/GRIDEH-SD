"""Validated public configuration and response contracts."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

CoverSample = Literal["dataset-mri", "smooth", "rings", "blocks"]


class Options(BaseModel):
    model_config = ConfigDict(extra="forbid")
    predictor: Literal["mean", "median", "directional", "local", "dual", "context"] = "median"
    policy: Literal["uniform", "region", "class"] = "uniform"
    label: Literal["Glioma", "Meningioma", "Pituitary tumor", "unknown"] = "unknown"
    threshold: int = Field(default=1, ge=0, le=8, strict=True)
    thresholds: tuple[int, int, int] | None = None
    compress: bool = True
    allow_hia: bool = False

    @model_validator(mode="after")
    def protected(self):
        if self.thresholds is not None and (
            any(not -1 <= value <= 8 for value in self.thresholds)
            or (not self.allow_hia and self.thresholds[2] != -1)
        ):
            raise ValueError("Thresholds must respect the HIA protection setting")
        return self


class Generate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: Literal["uniform", "banded", "speckled"] = "uniform"
    label: Literal["Glioma", "Meningioma", "Pituitary tumor", "unknown"] = "unknown"
    length: int = Field(default=3, ge=1, le=24, strict=True)
    provider: Literal["offline", "gemini"] = "offline"
    consent: bool = False
    sample: CoverSample | None = None
    options: Options | None = None


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    report_id: str = Field(min_length=20, max_length=40)
    confirmed: bool = False


class EditReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    report_id: str = Field(min_length=20, max_length=40)
    findings: str = Field(min_length=1, max_length=1000)
    sample: CoverSample | None = None
    options: Options | None = None


class AdminLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")
    password: str = Field(min_length=1, max_length=256)


class ReplacementKey(BaseModel):
    model_config = ConfigDict(extra="forbid")
    key: str = Field(min_length=20, max_length=128)
    activate: bool = False


class ProviderToggle(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool


class Result(BaseModel):
    model_config = ConfigDict(extra="allow")
    success: bool
