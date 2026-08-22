"""Diu si l'entorn està a punt i quin és el pas següent.

És la primera ordre que hauria d'executar qui obre el projecte per primer cop:
comprova les eines externes, diu quina part del material ja hi és i quina no, i
acaba amb la comanda que toca fer ara.

    python3 scripts/exams.py doctor

Codi de sortida: 0 si es pot treballar, 1 si falta alguna eina imprescindible.
"""

from __future__ import annotations

import shutil
import subprocess
import sys

from . import catalog, config, select, temari

OK, WARN, BAD = "✓", "·", "✗"

#: Eines externes: (executable, per a què serveix, imprescindible).
TOOLS = [
    ("pdftotext", "llegir text dels PDF (poppler)", True),
    ("pdftoppm", "renderitzar pàgines per llegir-les (poppler)", True),
    ("pdfimages", "extreure figures (poppler)", True),
    ("pdfinfo", "comptar pàgines (poppler)", True),
    ("latexmk", "compilar els exàmens", True),
    ("pdflatex", "compilar els exàmens", True),
]

#: Paquets de LaTeX que la classe `examen` necessita i que no són a totes les
#: instal·lacions mínimes.
TEX_PACKAGES = ["exam.cls", "ebgaramond.sty", "newtxmath.sty", "siunitx.sty", "babel.sty"]


def _line(mark: str, text: str, detail: str = "") -> None:
    print(f"  {mark} {text}{f'  — {detail}' if detail else ''}")


def check_tools() -> int:
    print("Eines externes")
    missing = 0
    for tool, purpose, required in TOOLS:
        path = shutil.which(tool)
        if path:
            _line(OK, tool, purpose)
        else:
            missing += required
            _line(BAD if required else WARN, tool, f"falta — {purpose}")
    if not shutil.which("kpsewhich"):
        return missing

    absent = [
        package for package in TEX_PACKAGES
        if subprocess.run(["kpsewhich", package], capture_output=True).returncode != 0
    ]
    if absent:
        _line(BAD, "paquets de LaTeX", f"falten: {', '.join(absent)}")
        missing += 1
    else:
        _line(OK, "paquets de LaTeX", ", ".join(p.split(".")[0] for p in TEX_PACKAGES))
    return missing


def count_pdfs() -> dict[str, int]:
    return {
        subject: len(list((config.PDFS_DIR / subject).glob("*/*.pdf")))
        if (config.PDFS_DIR / subject).exists() else 0
        for subject in config.SUBJECTS
    }


def check_material() -> list[str]:
    """Estat del material, i les comandes que falta executar."""
    print("\nMaterial")
    todo: list[str] = []

    if config.INFO_DIR.exists() and any(config.INFO_DIR.rglob("*.pdf")):
        _line(OK, "documentació oficial", str(config.INFO_DIR.relative_to(config.ROOT)))
    else:
        _line(BAD, "documentació oficial",
              f"falta {config.INFO_DIR.relative_to(config.ROOT)}/ — ve amb el repositori")

    for subject in sorted(config.SUBJECTS):
        name = f"temari de {config.subject_of(subject)}"
        condition = temari.state(subject)
        if condition == temari.CURRENT:
            _line(OK, name, str(config.temari_path(subject).relative_to(config.ROOT)))
        elif condition == temari.ABSENT:
            _line(WARN, name, "per generar")
            todo.append("/pau-init")
        else:
            _line(BAD, name, f"fet d'una versió anterior de "
                             f"{config.info_dir(subject).relative_to(config.ROOT)}/")
            todo.append("/pau-init")

    # BLOCKS, EXAM_PLAN i els punts surten dels mateixos PDF que el temari, però
    # els llegeix el codi i no es poden refer sols: aquí només s'avisa.
    for subject in temari.structure_review():
        _line(BAD, f"estructura de {config.subject_of(subject)}",
              "data/info/ ha canviat des que es van revisar BLOCKS i EXAM_PLAN")
        todo.append("/pau-check estructura")

    pdfs = count_pdfs()
    total = sum(pdfs.values())
    if total:
        _line(OK, "corpus de PAU",
              ", ".join(f"{n} PDF de {config.subject_of(s)}" for s, n in pdfs.items()))
    else:
        _line(WARN, "corpus de PAU", "buit")
        todo.append("/pau-init")

    pending = [pdf for pdf in catalog.source_pdfs() if not catalog.catalog_path_for(pdf).exists()]
    unrated = [e for _, _, e in catalog.exercises() if e.get("difficulty") is None]
    rated = sum(1 for _, _, _ in catalog.exercises()) - len(unrated)
    if total and (pending or unrated or not rated):
        _line(WARN, "catàleg",
              f"{rated} exercicis puntuats, {len(pending)} PDF per catalogar, "
              f"{len(unrated)} exercicis per puntuar")
        todo.append("/pau-rank")
    elif rated:
        _line(OK, "catàleg", f"{rated} exercicis classificats i puntuats")

    # Un catàleg complet amb les figures a mitges enganya: sembla que tot
    # estigui fet i després els exàmens no compilen.
    absent = [
        figure
        for _, _, exercise in catalog.exercises()
        for figure in exercise.get("figures", [])
        if not (config.FIGURES_DIR / figure).exists()
    ]
    if rated and absent:
        _line(BAD, "figures", f"el catàleg en referencia {len(absent)} que no hi són")
        todo.append("/pau-rank")

    exams = select.exam_files()
    if exams:
        _line(OK, "exàmens generats", ", ".join(e.name for e in exams))
    else:
        _line(WARN, "exàmens generats", "cap encara")
    if rated and not pending and not unrated:
        todo.append("/pau-create")

    return todo


def add_arguments(parser) -> None:  # noqa: D103 - no té opcions
    pass


def run(args) -> int:
    print(f"Projecte: {config.ROOT}")
    print(f"Python:   {sys.version.split()[0]}\n")
    missing = check_tools()
    todo = check_material()

    print()
    if missing:
        print("Falten eines imprescindibles. A macOS: `brew install poppler` i una "
              "instal·lació de TeX Live (MacTeX).")
        return 1

    # `todo` ja surt en ordre: init, rank, create.
    print(f"Pas següent: {todo[0]}" if todo else "Tot a punt. Pots fer `/pau-create`.")
    return 0
