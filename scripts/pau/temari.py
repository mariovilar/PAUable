"""Estat del temari oficial de cada assignatura, i empremta de `data/info/`.

El temari surt del currículum i de l'estructura de la prova, que són PDF de
`data/info/`: l'escriu l'agent `pau-temari` llegint-los. Aquesta ordre no
l'escriu, el **vigila**: calcula l'empremta del material oficial i la compara
amb la que va quedar segellada al fitxer generat.

    python3 scripts/exams.py temari              # estat
    python3 scripts/exams.py temari --stamp -s fisi   # segella el que s'acaba de refer
    python3 scripts/exams.py temari --empremtes  # per actualitzar REVISED_INFO

Així, quan la normativa canvia, l'única cosa que ha de fer qui el manté és
posar els PDF nous a `data/info/`: la resta ho detecta el projecte.
"""

from __future__ import annotations

import hashlib
import re
from functools import lru_cache
from pathlib import Path

from . import config

#: Longitud de l'empremta que s'escriu als fitxers. Amb 12 dígits hexadecimals
#: n'hi ha de sobra per detectar un canvi de material.
DIGEST_LENGTH = 12

#: Línia que segella un fitxer generat amb l'empremta del material que el va
#: originar. La posa `--stamp` i la torna a llegir `stamped()`. La ruta no es
#: fixa aquí: la mana `config`.
STAMP = re.compile(r"^%%\s*Empremta de \S+?:\s*([0-9a-f]+)", re.M)

ABSENT, STALE, CURRENT = "absent", "obsolet", "al dia"


def info_pdfs(subject: str) -> list[Path]:
    """El material oficial d'una assignatura, en ordre estable."""
    return sorted(config.info_dir(subject).glob("*.pdf"))


@lru_cache(maxsize=None)
def fingerprint(subject: str) -> str:
    """Empremta del material oficial: canvia si se n'afegeix, treu o edita cap.

    Es memoritza perquè una sola execució la demana uns quants cops i llegir
    tots els PDF cada vegada no aporta res: dins d'un procés, el disc no canvia.
    """
    digest = hashlib.sha256()
    for path in info_pdfs(subject):
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()[:DIGEST_LENGTH]


def stamped(subject: str) -> str | None:
    """L'empremta escrita al temari: `None` si no hi ha fitxer, `""` si no en porta."""
    path = config.temari_path(subject)
    if not path.exists():
        return None
    match = STAMP.search(path.read_text(encoding="utf-8"))
    return match.group(1) if match else ""


def state(subject: str) -> str:
    """`absent`, `obsolet` o `al dia`.

    Un temari sense segell compta com a obsolet: no es pot saber de quin
    material va sortir, i donar-lo per bo és el que faria que un canvi de
    normativa passés desapercebut.
    """
    mark = stamped(subject)
    if mark is None:
        return ABSENT
    return CURRENT if mark == fingerprint(subject) else STALE


def stamp(subject: str) -> Path:
    """Escriu al temari l'empremta del material actual. Es crida en refer-lo."""
    path = config.temari_path(subject)
    if not path.exists():
        raise FileNotFoundError(path)
    line = (f"%% Empremta de {config.info_dir(subject).relative_to(config.ROOT)}: "
            f"{fingerprint(subject)} "
            f"({config.plural(len(info_pdfs(subject)), 'PDF', 'PDF')}). "
            f"Si canvia, el temari s'ha de refer.")
    text = path.read_text(encoding="utf-8")
    if STAMP.search(text):
        text = STAMP.sub(line, text, count=1)
    else:
        # Al final de la capçalera de comentaris, sigui com sigui el fitxer:
        # posar-la abans del títol quedaria estrany.
        lines = text.splitlines()
        end = 0
        while end < len(lines) and lines[end].startswith("%%"):
            end += 1
        lines.insert(end, line)
        text = "\n".join(lines) + "\n"
    path.write_text(text, encoding="utf-8")
    return path


def structure_review() -> list[str]:
    """Assignatures on `data/info/` ha canviat des que es va revisar el codi.

    `BLOCKS`, `EXAM_PLAN` i els punts de la prova surten dels mateixos PDF que
    el temari, però no es poden regenerar: són el que llegeixen `select` i
    `check`. El que sí que es pot és no deixar que un canvi passi de llarg.
    """
    return [
        subject for subject in sorted(config.SUBJECTS)
        if config.REVISED_INFO.get(subject) != fingerprint(subject)
    ]


# --- Línia d'ordres --------------------------------------------------------


def add_arguments(parser) -> None:
    parser.add_argument(
        "-s", "--subject", action="append", choices=sorted(config.SUBJECTS),
        default=[], help="assignatura (repetible); per defecte, totes",
    )
    parser.add_argument(
        "--stamp", action="store_true",
        help="segella el temari amb l'empremta del material actual (després de refer-lo)",
    )
    parser.add_argument(
        "--empremtes", action="store_true",
        help="imprimeix les empremtes de data/info/, per actualitzar REVISED_INFO",
    )


def run(args) -> int:
    subjects = args.subject or sorted(config.SUBJECTS)

    if args.empremtes:
        # Sempre totes: això es copia sencer a config.py, i un bloc amb una sola
        # assignatura deixaria l'altra sense empremta i avisant per sempre.
        print("REVISED_INFO = {")
        for subject in sorted(config.SUBJECTS):
            print(f'    "{subject}": "{fingerprint(subject)}",')
        print("}")
        if args.subject:
            print("\n(--empremtes ignora -s: el bloc s'ha de copiar sencer.)")
        return 0

    if args.stamp:
        for subject in subjects:
            try:
                print(f"{stamp(subject)}: segellat amb {fingerprint(subject)}")
            except FileNotFoundError as error:
                print(f"No existeix {error}: escriu-lo abans de segellar-lo")
                return 1
        return 0

    problems = 0
    for subject in subjects:
        name = config.subject_of(subject)
        condition = state(subject)
        if condition == ABSENT:
            print(f"{name}: no hi ha temari. Fes `/pau-init`.")
            problems += 1
        elif condition == STALE:
            print(f"{name}: el temari no correspon al material de "
                  f"{config.info_dir(subject).relative_to(config.ROOT)}/. "
                  f"Fes `/pau-init` per refer-lo.")
            problems += 1
        else:
            print(f"{name}: al dia amb {config.info_dir(subject).relative_to(config.ROOT)}/.")

    # Tot per stdout: això és un informe d'estat, i el senyal el porta el codi
    # de sortida.
    for subject in structure_review():
        print(f"{config.subject_of(subject)}: data/info/ ha canviat des que es van "
              f"revisar BLOCKS i EXAM_PLAN a config.py. Fes `/pau-check estructura`.")
        problems += 1

    return 1 if problems else 0
