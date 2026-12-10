import struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pytest
from PIL import Image
from mote_tool import library, opus, __main__ as cli

def fake_opus(path, head=b"OpusHead"):
    path.parent.mkdir(parents=True, exist_ok=True)
    pkt = head + bytes([1, 2]) + struct.pack("<HIhB", 312, 48000, 0, 0)
    page = b"OggS" + bytes([0, 2]) + bytes(8) + bytes(4) + bytes(4) + bytes(4) + bytes([1, len(pkt)]) + pkt
    path.write_bytes(page + b"x" * 100)

@pytest.fixture
def src(tmp_path):
    s = tmp_path / "bwe"
    fake_opus(s / "Artist A" / "Album 1" / "01 - First.opus")
    fake_opus(s / "Artist A" / "Album 1" / "02 - Sec:ond?.opus")
    fake_opus(s / "Artist A" / "Album 1" / "bad.opus", head=b"OpusTags")
    (s / "Artist A" / "Album 1" / "x.mp3").write_bytes(b"ID3")
    Image.new("RGB", (400, 300), (200, 30, 30)).save(s / "Artist A" / "Album 1" / "cover.jpg")
    return s

def test_check_ok_and_bad(tmp_path):
    fake_opus(tmp_path / "a.opus"); assert opus.check_ogg_opus(tmp_path / "a.opus")[0]
    (tmp_path / "b.opus").write_bytes(b"RIFF" + bytes(100)); assert not opus.check_ogg_opus(tmp_path / "b.opus")[0]
    (tmp_path / "c.opus").write_bytes(b"Og"); assert not opus.check_ogg_opus(tmp_path / "c.opus")[0]

def test_scan(src):
    s = library.scan(src)
    assert [t.number for t in s.tracks] == [1, 2]
    assert len(s.rejected) == 2
    assert s.tracks[1].rel == "Artist A/Album 1/02 Sec_ond_.opus"

def test_build_layout(src, tmp_path):
    card = tmp_path / "card"
    library.build(src, card, log=lambda *_: None)
    assert (card / "MUSIC/Artist A/Album 1/01 First.opus").is_file()
    cov = Image.open(card / "MUSIC/Artist A/Album 1/cover.png")
    assert cov.size == (128, 128)
    pl = (card / "PLAYLISTS/Artist A - Album 1.m3u8").read_text(encoding="utf-8")
    lines = pl.splitlines()
    assert lines[0] == "#EXTM3U" and "\\" not in pl
    # every entry must resolve relative to the playlist file
    for e in lines[1:]:
        assert (card / "PLAYLISTS" / e).resolve().is_file()
    assert (card / "DECKS").is_dir() and (card / "MOTE/state").is_dir()

def test_dry_run_writes_nothing(src, tmp_path):
    card = tmp_path / "card"
    library.build(src, card, dry_run=True, log=lambda *_: None)
    assert not card.exists()

def test_cli(src, tmp_path, capsys):
    assert cli.main(["check", str(src)]) == 1
    assert cli.main(["copy", str(src), str(tmp_path / "c")]) == 0
