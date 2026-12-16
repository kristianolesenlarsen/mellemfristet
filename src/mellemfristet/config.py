"""Load and check config.toml."""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Config:
    horizon: int
    headline_scenario: str
    scenarios: dict[str, str]
    borrowed: dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        if self.headline_scenario not in self.scenarios:
            raise ValueError(f"Unknown headline scenario: {self.headline_scenario!r}")
        for variable, reason in self.borrowed.items():
            if not str(reason).strip():
                raise ValueError(f"Borrowed input {variable!r} needs a reason")


def load_config(path: Path = ROOT / "config.toml") -> Config:
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    return Config(
        horizon=raw["projection"]["horizon"],
        headline_scenario=raw["projection"]["headline_scenario"],
        scenarios=raw["scenarios"],
        borrowed=raw.get("borrowed", {}),
    )
