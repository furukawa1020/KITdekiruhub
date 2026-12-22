import argparse
import importlib
import pkgutil
import sqlite3
import sys

from . import commands


def command(group, name, summary, handler):
    parser = group.add_parser(name, help=summary, description=summary)
    parser.set_defaults(run=handler)
    return parser


def build():
    parser = argparse.ArgumentParser(prog="python -m kit", description="KIT ｜ 情報系の院試コーチ")
    parser.add_argument("--version", action="version", version="KIT 0.1")
    group = parser.add_subparsers(metavar="項目")
    for item in pkgutil.iter_modules(commands.__path__):
        if not item.name.startswith("_"):
            importlib.import_module(f"kit.commands.{item.name}").register(group)
    return parser


def main(argv=None):
    parser = build()
    args = parser.parse_args(argv)
    try:
        if not hasattr(args, "run"):
            from .home import landing
            return landing()
        return args.run(args) or 0
    except (EOFError, KeyboardInterrupt):
        print("\nここで休憩します。")
        return 130
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(f"確認してください ｜ {exc}", file=sys.stderr)
        return 1
