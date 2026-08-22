#!/usr/bin/env python3
"""Punt d'entrada de la suite d'scripts del projecte d'exàmens.

    python3 scripts/exams.py --help
    python3 scripts/exams.py download

Per afegir una ordre nova: crea `scripts/pau/<ordre>.py` amb `add_arguments()`
i `run()`, i afegeix-la a COMMANDS.
"""

from __future__ import annotations

import argparse
import sys

from pau import catalog, check, doctor, download, pdf, select, temari

#: Nom de l'ordre -> mòdul que la implementa.
#: L'ordre en què surten a `--help` és l'ordre en què s'utilitzen.
COMMANDS = {
    "doctor": doctor,
    "download": download,
    "temari": temari,
    "pdf": pdf,
    "catalog": catalog,
    "select": select,
    "check": check,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="exams",
        description="Utilitats del projecte d'exàmens.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name, module in COMMANDS.items():
        subparser = subparsers.add_parser(
            name, help=(module.__doc__ or "").strip().splitlines()[0]
        )
        module.add_arguments(subparser)
        subparser.set_defaults(run=module.run)

    args = parser.parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
