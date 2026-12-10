import argparse, sys
from . import library

def main(argv=None):
    ap = argparse.ArgumentParser(prog="mote_tool", description="Copy to Mote: BWE Studio folder -> card layout")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check files are Ogg Opus; change nothing")
    c.add_argument("src")
    b = sub.add_parser("copy", help="copy to card (Copy to Mote)")
    b.add_argument("src"); b.add_argument("card", help="card root, for example E:\\")
    b.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        s = library.scan(a.src)
        for p, why in s.rejected: print(f"BAD  {p}: {why}")
        print(f"{len(s.tracks)} Opus tracks, {len(s.rejected)} rejected")
        return 1 if s.rejected else 0
    s = library.build(a.src, a.card, dry_run=a.dry_run)
    print(f"{len(s.tracks)} tracks, {len(s.rejected)} skipped" + (" (dry run)" if a.dry_run else ""))
    return 0

if __name__ == "__main__":
    sys.exit(main())
