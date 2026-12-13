from app import __version__
from scripts.release_notes import notes, section

CHANGELOG = """# Changelog

# 1.1.0
- new: a
- fixed: b

# 1.0.1
- old
"""


def test_section():
    assert section(CHANGELOG, "1.1.0") == "- new: a\n- fixed: b"
    assert section(CHANGELOG, "1.0.1") == "- old"
    assert section(CHANGELOG, "2.0.0") is None


def test_current_version_has_notes():
    text = notes(__version__)          # la release fallaría sin ellas
    assert "## English" in text and "## Español" in text
