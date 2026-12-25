"""Smoke checks for the package scaffold."""

import contentforge


def test_package_exposes_version() -> None:
    assert contentforge.__version__ == "0.1.0"
