"""Settings, read from environment variables (see CLAUDE.md for the meaning of each)."""

from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    asset_dir: Path = Path("/app/assets")
    frames_dir: Path | None = None  # default: <asset_dir>/frames
    seed: int = 42
    asset_count: int = Field(10_000, ge=1)
    export_fail_rate: float = Field(0.2, ge=0.0, le=1.0)
    export_time_scale: float = Field(1.0, gt=0.0)
    export_ttl_seconds: int = Field(600, ge=0)
    # Long-running jobs (/api/jobs). The service never runs a job shorter than 45 s.
    job_duration_seconds: int = Field(60, ge=45)
    # Test-only multiplier for all job times. It can bring a job below 45 s.
    job_time_scale: float = Field(1.0, gt=0.0, le=1.0)
    job_ttl_seconds: int = Field(600, ge=0)
    max_delay_ms: int = Field(10_000, ge=0)
    rate_limit: str = "120/minute"
    public_base_url: str = ""

    @model_validator(mode="after")
    def _default_frames_dir(self) -> "Settings":
        if self.frames_dir is None:
            self.frames_dir = self.asset_dir / "frames"
        return self

    @property
    def effective_job_duration_seconds(self) -> float:
        """Return the total job duration in seconds, after the time scale.

        The total includes the queued time and the running time.
        """
        return self.job_duration_seconds * self.job_time_scale


settings = Settings()
