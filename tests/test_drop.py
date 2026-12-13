from PIL import Image

from app.core.drop import pages_for, route_drop


def touch(path):
    path.write_bytes(b"")
    return str(path)


def still(path):
    Image.new("RGB", (8, 8)).save(path)
    return str(path)


def animated(path):
    frames = [Image.new("RGBA", (8, 8), (i * 80, 0, 0, 255)) for i in range(3)]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=100, loop=0)
    return str(path)


def test_pages_for(tmp_path):
    assert pages_for(touch(tmp_path / "a.mkv")) == ["videos"]
    assert pages_for(touch(tmp_path / "a.mp4")) == ["videos", "animations"]
    assert pages_for(touch(tmp_path / "a.gif")) == ["animations"]
    assert pages_for(touch(tmp_path / "a.ogg")) == ["audio"]
    assert pages_for(still(tmp_path / "a.png")) == ["images"]
    assert pages_for(animated(tmp_path / "b.png")) == ["animations"]
    assert pages_for(touch(tmp_path / "a.txt")) == []


def test_route_keeps_current_page_when_it_accepts(tmp_path):
    mp4 = touch(tmp_path / "clip.mp4")
    assert route_drop([mp4], "animations", False) == ("animations", [mp4], 0)
    assert route_drop([mp4], "history", False) == ("videos", [mp4], 0)


def test_route_goes_to_majority_and_counts_skipped(tmp_path):
    a, b, img = touch(tmp_path / "a.ogg"), touch(tmp_path / "b.mp3"), still(tmp_path / "c.jpg")
    txt = touch(tmp_path / "d.txt")
    assert route_drop([a, b, img, txt], "videos", False) == ("audio", [a, b], 2)


def test_route_expands_folders(tmp_path):
    (tmp_path / "sub").mkdir()
    a = touch(tmp_path / "sub" / "a.mp3")
    assert route_drop([str(tmp_path)], "audio", True) == ("audio", [a], 0)
    assert route_drop([str(tmp_path / "nada.txt")], "audio", True) == (None, [], 1)
