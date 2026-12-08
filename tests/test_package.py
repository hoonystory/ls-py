"""Verify the package's public import surface."""

import ls_py


def test_package_is_importable() -> None:
    assert ls_py.__version__ == "0.1.0"
