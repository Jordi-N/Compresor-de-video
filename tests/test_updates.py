"""Lógica pura del actualizador (sin red)."""
import pytest

from app.core import updates as U


@pytest.mark.parametrize("tag, current, newer", [
    ("v1.1.0", "1.0.1", True),
    ("v1.0.1", "1.0.1", False),
    ("v1.0.0", "1.0.1", False),
    ("v1.10.0", "1.9.9", True),          # números, no texto
    ("beta", "1.0.0", False),
    ("", "1.0.0", False),
])
def test_is_newer(tag, current, newer):
    assert U.is_newer(tag, current) is newer


def test_pick_asset():
    assets = [{"name": n} for n in ("gestor-multimedia-1.1.0-windows-x64-portable.zip",
                                    "gestor-multimedia-1.1.0-windows-x64-setup.exe",
                                    "gestor-multimedia-1.1.0-linux-x64-portable.tar.gz")]
    assert U.pick_asset(assets, "setup")["name"].endswith("setup.exe")
    assert U.pick_asset(assets, "linux")["name"].endswith(".tar.gz")
    assert U.pick_asset(assets, "portable") is None


def test_download_refuses_without_digest():
    with pytest.raises(RuntimeError):
        U.download({"name": "x.exe", "url": "https://example.invalid/x.exe", "digest": ""})
