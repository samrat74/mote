"""Scan a BWE Studio output folder and build the Mote card layout."""
import re, shutil
from dataclasses import dataclass, field
from pathlib import Path
from .opus import check_ogg_opus, is_opus_name

COVER_NAMES = ("cover", "folder", "front", "albumart")
IMG_EXT = (".png", ".jpg", ".jpeg", ".bmp")
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

def safe(name, fallback="Unknown"):
    """FAT-safe path part."""
    s = _BAD.sub("_", name).strip(" .")
    return s[:80] or fallback

@dataclass
class Track:
    src: Path
    artist: str
    album: str
    title: str
    number: int

    @property
    def rel(self):
        n = f"{self.number:02d} " if self.number else ""
        return f"{safe(self.artist)}/{safe(self.album)}/{n}{safe(self.title)}.opus"

@dataclass
class Scan:
    tracks: list = field(default_factory=list)
    rejected: list = field(default_factory=list)   # (path, reason)
    covers: dict = field(default_factory=dict)      # (artist, album) -> image path

def _parse_name(stem):
    m = re.match(r"^\s*(\d{1,3})\s*[-_. ]\s*(.+)$", stem)
    return (int(m.group(1)), m.group(2).strip()) if m else (0, stem.strip())

def scan(src):
    """Layout guess: <src>/<artist>/<album>/file, <src>/<album>/file or <src>/file."""
    src = Path(src)
    if not src.is_dir():
        raise FileNotFoundError(f"not a folder: {src}")
    out = Scan()
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        parts = p.relative_to(src).parts[:-1]
        artist = parts[-2] if len(parts) >= 2 else ("Unknown" if len(parts) == 0 else parts[0])
        album = parts[-1] if parts else "Singles"
        if len(parts) == 1:
            artist = "Unknown"
        if is_opus_name(p) or p.suffix.lower() in (".ogg", ".oga"):
            ok, why = check_ogg_opus(p)
            if not ok:
                out.rejected.append((p, why)); continue
            n, title = _parse_name(p.stem)
            out.tracks.append(Track(p, artist, album, title, n))
        elif p.suffix.lower() in IMG_EXT and p.stem.lower() in COVER_NAMES:
            out.covers.setdefault((artist, album), p)
        elif p.suffix.lower() in (".mp3", ".flac", ".wav", ".m4a", ".aac", ".wma"):
            out.rejected.append((p, "not Opus (convert with BWE Studio)"))
    out.tracks.sort(key=lambda t: (t.artist.lower(), t.album.lower(), t.number, t.title.lower()))
    return out

def make_cover(img_path, dest, size=128):
    """Centre-crop to square, resize to size x size, save PNG (RGB)."""
    from PIL import Image
    with Image.open(img_path) as im:
        im = im.convert("RGB")
        w, h = im.size
        s = min(w, h)
        im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
        im = im.resize((size, size), Image.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, "PNG", optimize=True)

def m3u8_text(entries):
    return "#EXTM3U\n" + "".join(f"{e}\n" for e in entries)

def album_playlists(tracks):
    """Return {playlist name: [paths relative to /PLAYLISTS/]} one per album."""
    by = {}
    for t in tracks:
        by.setdefault((t.artist, t.album), []).append(t)
    res = {}
    for (ar, al), ts in by.items():
        name = safe(f"{ar} - {al}") if ar != "Unknown" else safe(al)
        res[name] = ["../MUSIC/" + t.rel for t in ts]   # relative to the playlist file
    return res

def build(src, card, dry_run=False, log=print):
    """Copy to the card layout. Returns the Scan. Never deletes anything."""
    s = scan(src)
    card = Path(card)
    for p, why in s.rejected:
        log(f"SKIP {p}: {why}")
    for t in s.tracks:
        dst = card / "MUSIC" / t.rel
        if dst.exists() and dst.stat().st_size == t.src.stat().st_size:
            log(f"same  {t.rel}"); continue
        log(f"copy  {t.rel}")
        if not dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(t.src, dst)
    for (ar, al), img in s.covers.items():
        if not any(t.artist == ar and t.album == al for t in s.tracks):
            continue
        dst = card / "MUSIC" / safe(ar) / safe(al) / "cover.png"
        log(f"cover {dst.relative_to(card).as_posix()}")
        if not dry_run:
            make_cover(img, dst)
    for name, entries in album_playlists(s.tracks).items():
        dst = card / "PLAYLISTS" / f"{name}.m3u8"
        log(f"list  PLAYLISTS/{name}.m3u8 ({len(entries)} tracks)")
        if not dry_run:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(m3u8_text(entries), encoding="utf-8", newline="\n")
    if not dry_run:
        for d in ("DECKS", "MOTE/state"):
            (card / d).mkdir(parents=True, exist_ok=True)
    return s
