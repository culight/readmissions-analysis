# Objective: Shared pytest fixtures
# Developer Notes:

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest


@pytest.fixture
def write_yaml(tmp_path: Path):
    """Return a helper that writes a dedented YAML file under tmp_path."""

    def _write_yaml(contents: str, name: str = "config.yaml") -> Path:
        path = tmp_path / name
        path.write_text(textwrap.dedent(contents).lstrip(), encoding="utf-8")
        return path

    return _write_yaml
