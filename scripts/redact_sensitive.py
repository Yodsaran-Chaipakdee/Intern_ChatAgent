#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
from common import redact


def main() -> None:
    ap = argparse.ArgumentParser(description="Redact sensitive data from a text file and print to stdout")
    ap.add_argument("path")
    ap.add_argument("--redact-urls", action="store_true")
    args = ap.parse_args()
    text = Path(args.path).read_text(encoding="utf-8", errors="replace")
    print(redact(text, redact_urls=args.redact_urls))

if __name__ == "__main__":
    main()
