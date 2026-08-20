"""CLI entry for opls."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from opls import __version__


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="opls",
        description="Minimal tabbed terminal text editor.",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="Files to open (directories set the browser root).",
    )
    parser.add_argument(
        "-n",
        "--new",
        action="store_true",
        help="Open an untitled empty buffer (default is browser only when no files are given).",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to config.toml (default: ~/.config/opls/config.toml).",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    files: list[Path] = []
    root: Path | None = None

    for path in args.paths:
        expanded = path.expanduser()
        if expanded.is_dir():
            root = expanded.resolve()
        else:
            files.append(expanded)

    if root is None:
        if files:
            parent = files[0].expanduser().resolve().parent
            root = parent if parent.exists() else Path.cwd()
        else:
            root = Path.cwd()

    try:
        from opls.app import OplsApp
        from opls.config import load_config
    except ImportError as error:
        print(f"opls requires Textual: {error}", file=sys.stderr)
        return 2

    try:
        config = load_config(args.config)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2

    app = OplsApp(
        root=root,
        files=files,
        config=config,
        open_untitled=args.new,
    )
    app.run()
    return 0
