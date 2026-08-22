"""Descarrega enunciats i correccions de les PAU a `data/pdfs/<assig>/<any>/`.

Ús habitual (des de l'arrel del projecte)::

    python3 scripts/exams.py download              # tots els anys, tot
    python3 scripts/exams.py download -s fisi -c j # física, juny
    python3 scripts/exams.py download --dry-run    # només diu què faria

L'ordre és idempotent: els fitxers que ja hi són no es tornen a baixar tret
que es passi `--force`.
"""

from __future__ import annotations

import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from . import config

USER_AGENT = "exams-project/1.0 (descarrega d'exàmens PAU per a ús docent)"

#: Reintents davant d'errors transitoris (xarxa, 429, 5xx).
MAX_ATTEMPTS = 3
RETRY_BACKOFF = 2.0


class Outcome(Enum):
    DOWNLOADED = "baixat"
    SKIPPED = "ja hi era"
    MISSING = "no disponible"
    FAILED = "error"


@dataclass(frozen=True)
class Document:
    """Un PDF concret de les PAU."""

    subject: str
    year: int
    convocation: str
    doc_type: str
    variant: str = ""

    @property
    def filename(self) -> str:
        return (
            f"pau_{self.subject}{self.year % 100:02d}"
            f"{self.convocation}{self.doc_type}{self.variant}.pdf"
        )

    @property
    def url(self) -> str:
        return f"{config.BASE_URL}/{self.filename}"

    @property
    def path(self) -> Path:
        return config.PDFS_DIR / self.subject / str(self.year) / self.filename

    def __str__(self) -> str:
        label = config.VARIANTS[self.variant]
        return (
            f"{config.SUBJECTS[self.subject]} {self.year} "
            f"{config.CONVOCATIONS[self.convocation]} "
            f"({config.DOC_TYPES[self.doc_type]}{f', {label}' if label else ''})"
        )


def documents(subjects, years, convocations, variants) -> list[Document]:
    """Totes les combinacions demanades, en ordre estable."""
    return [
        Document(subject, year, convocation, doc_type, variant)
        for subject in subjects
        for year in years
        for convocation in convocations
        for doc_type in config.DOC_TYPES
        for variant in variants
    ]


def _fetch(url: str, timeout: float) -> bytes | None:
    """Retorna el cos de la resposta, o None si el recurs no existeix (404).

    Reintenta els errors transitoris; propaga la resta.
    """
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            if error.code not in (429, 500, 502, 503, 504) or attempt == MAX_ATTEMPTS:
                raise
        except OSError:
            # URLError i els timeouts de socket en són subclasses; capturar
            # OSError els cobreix tots en qualsevol versió de Python.
            if attempt == MAX_ATTEMPTS:
                raise
        time.sleep(RETRY_BACKOFF * attempt)
    return None


def download(document: Document, *, force: bool, dry_run: bool, timeout: float):
    """Baixa un document i retorna `(Outcome, detall)`."""
    if document.path.exists() and not force:
        return Outcome.SKIPPED, ""

    if dry_run:
        return Outcome.DOWNLOADED, "(simulat)"

    try:
        payload = _fetch(document.url, timeout)
    except Exception as error:  # xarxa, TLS, HTTP no recuperable...
        return Outcome.FAILED, f"{type(error).__name__}: {error}"

    if payload is None:
        return Outcome.MISSING, ""
    if not payload.startswith(b"%PDF"):
        return Outcome.FAILED, "la resposta no és un PDF"

    document.path.parent.mkdir(parents=True, exist_ok=True)
    # Escriptura atòmica: si s'interromp, no queda un PDF truncat que després
    # es consideri "ja hi era".
    partial = document.path.with_name(document.path.name + ".part")
    partial.write_bytes(payload)
    partial.replace(document.path)
    return Outcome.DOWNLOADED, f"{len(payload) / 1024:.0f} kB"


# --- Línia d'ordres --------------------------------------------------------


def add_arguments(parser) -> None:
    parser.add_argument(
        "-s",
        "--subject",
        dest="subjects",
        action="append",
        choices=sorted(config.SUBJECTS),
        help="assignatura a baixar (repetible; per defecte, totes)",
    )
    parser.add_argument(
        "--from-year",
        type=int,
        default=config.FIRST_YEAR,
        help=f"primer any (per defecte {config.FIRST_YEAR})",
    )
    parser.add_argument(
        "--to-year",
        type=int,
        default=config.LAST_YEAR,
        help=f"darrer any (per defecte {config.LAST_YEAR})",
    )
    parser.add_argument(
        "-c",
        "--convocation",
        dest="convocations",
        action="append",
        choices=sorted(config.CONVOCATIONS),
        help="convocatòria: `j` (juny) o `s` (setembre); repetible, per defecte totes dues",
    )
    parser.add_argument(
        "--tei",
        action="store_true",
        help="inclou la sèrie `_tei` (només existeix el juny de 2024 i 2025)",
    )
    parser.add_argument(
        "-f", "--force", action="store_true", help="torna a baixar els fitxers existents"
    )
    parser.add_argument(
        "-n", "--dry-run", action="store_true", help="mostra què faria sense baixar res"
    )
    parser.add_argument(
        "-j", "--jobs", type=int, default=4, help="descàrregues simultànies (per defecte 4)"
    )
    parser.add_argument(
        "--timeout", type=float, default=30.0, help="temps màxim per petició, en segons"
    )


def run(args) -> int:
    subjects = args.subjects or sorted(config.SUBJECTS)
    if args.from_year > args.to_year:
        print("L'any inicial és posterior al final.")
        return 2

    years = range(args.from_year, args.to_year + 1)
    convocations = args.convocations or sorted(config.CONVOCATIONS)
    variants = ["", "_tei"] if args.tei else [""]
    pending = documents(subjects, years, convocations, variants)
    counts = dict.fromkeys(Outcome, 0)

    print(
        f"Descarregant {len(pending)} documents "
        f"({', '.join(config.SUBJECTS[s] for s in subjects)}; "
        f"{args.from_year}-{args.to_year}; "
        f"{', '.join(config.CONVOCATIONS[c] for c in convocations)}) "
        f"a {config.PDFS_DIR}\n"
    )

    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        results = pool.map(
            lambda document: (
                document,
                *download(
                    document, force=args.force, dry_run=args.dry_run, timeout=args.timeout
                ),
            ),
            pending,
        )
        for document, outcome, detail in results:
            counts[outcome] += 1
            print(f"  {outcome.value:<14} {document}{f'  {detail}' if detail else ''}")

    print(
        "\nResum: "
        + ", ".join(f"{counts[outcome]} {outcome.value}" for outcome in Outcome)
    )
    return 1 if counts[Outcome.FAILED] else 0
