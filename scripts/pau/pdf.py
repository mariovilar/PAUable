"""Extreu material dels PDF de les PAU: pàgines renderitzades, figures i text.

El contingut es llegeix sempre de pàgines renderitzades, mai de `pdftotext`: a
matemàtiques les fórmules són imatges incrustades i el text pla les perd sense
avisar.

    python3 scripts/exams.py pdf <fitxer> --pages 2-5 --render
    python3 scripts/exams.py pdf <fitxer> --pages 6 --figures --out data/figures/fisi/2025
    python3 scripts/exams.py pdf <fitxer> --pages 2-5 --text

Requereix poppler (`pdftoppm`, `pdfimages`, `pdftotext`), que ja s'utilitza al
projecte i ve amb qualsevol instal·lació de TeX Live o de `brew install poppler`.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

from . import config

#: 150 ppp: prou per llegir una fórmula, prou poc per no fer imatges enormes.
RENDER_DPI = 150

#: Pàgines renderitzades. Contingut regenerable.
PAGES_DIR = config.BUILD_DIR / "pages"

#: Figures que acaben als exàmens.
FIGURES_DIR = config.FIGURES_DIR

REQUIRED_TOOLS = ("pdftoppm", "pdfimages", "pdftotext")


class ToolMissing(RuntimeError):
    pass


def _run(command: list[str]) -> str:
    tool = command[0]
    if shutil.which(tool) is None:
        raise ToolMissing(f"falta l'eina «{tool}» (instal·la poppler)")
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{tool} ha fallat: {result.stderr.strip()}")
    return result.stdout


def parse_pages(spec: str) -> list[int]:
    """Converteix «3», «2-5», «2,4,6» o «2-4,8» en una llista de pàgines.

    Els exercicis d'un examen estan escampats per pàgines no contigües, així
    que acceptar llistes estalvia una crida per pàgina.
    """
    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        match = re.fullmatch(r"(\d+)\s*(?:-\s*(\d+))?", part)
        if not match:
            raise ValueError(
                f"pàgines invàlides: {part!r} (usa «3», «2-5», «2,4,6» o «2-4,8»)"
            )
        first = int(match.group(1))
        last = int(match.group(2) or first)
        if last < first:
            raise ValueError(f"rang de pàgines invertit: {part!r}")
        pages.update(range(first, last + 1))
    if not pages:
        raise ValueError(f"cap pàgina indicada a {spec!r}")
    return sorted(pages)


def runs(pages: list[int]) -> list[tuple[int, int]]:
    """Agrupa una llista de pàgines en trams contigus, per fer menys crides."""
    grouped: list[tuple[int, int]] = []
    for page in pages:
        if grouped and page == grouped[-1][1] + 1:
            grouped[-1] = (grouped[-1][0], page)
        else:
            grouped.append((page, page))
    return grouped


def page_count(pdf: Path) -> int:
    for line in _run(["pdfinfo", str(pdf)]).splitlines():
        if line.startswith("Pages:"):
            return int(line.split()[1])
    raise RuntimeError(f"no s'ha pogut llegir el nombre de pàgines de {pdf}")


def render(pdf: Path, pages: list[int], dpi: int = RENDER_DPI) -> list[Path]:
    """Renderitza les pàgines indicades a PNG i retorna els fitxers creats."""
    out_dir = PAGES_DIR / pdf.stem
    out_dir.mkdir(parents=True, exist_ok=True)
    for first, last in runs(pages):
        _run(
            ["pdftoppm", "-png", "-r", str(dpi), "-f", str(first), "-l", str(last),
             str(pdf), str(out_dir / "p")]
        )
    # pdftoppm omple el número amb zeros fins a l'amplada del total de pàgines:
    # `p-5.png` en un document de nou i `p-05.png` en un de dotze.
    found = {}
    for path in out_dir.glob("p-*.png"):
        match = re.fullmatch(r"p-(\d+)", path.stem)
        if match:
            found[int(match.group(1))] = path
    return [found[page] for page in pages if page in found]


def figures(pdf: Path, pages: list[int], out_dir: Path) -> list[Path]:
    """Extreu les imatges incrustades d'un rang de pàgines.

    Surten a la resolució original del PDF, que és la millor disponible:
    renderitzar la pàgina i retallar-la només l'ampliaria.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    before = set(out_dir.glob("*.png"))
    # `-p` posa el número de pàgina al nom. Sense això pdfimages numera tot el
    # rang correlativament i totes semblen venir de la primera pàgina.
    for first, last in runs(pages):
        _run(
            ["pdfimages", "-png", "-p", "-f", str(first), "-l", str(last),
             str(pdf), str(out_dir / pdf.stem)]
        )
    return sorted(set(out_dir.glob("*.png")) - before)


def text(pdf: Path, pages: list[int]) -> str:
    return "".join(
        _run(["pdftotext", "-layout", "-f", str(first), "-l", str(last), str(pdf), "-"])
        for first, last in runs(pages)
    )


# --- Línia d'ordres --------------------------------------------------------


def add_arguments(parser) -> None:
    parser.add_argument("pdf", type=Path, help="fitxer PDF del corpus")
    parser.add_argument(
        "-p", "--pages", default=None,
        help="pàgines: «3», «2-5», «2,4,6» o «2-4,8» (per defecte, totes)"
    )
    parser.add_argument("--render", action="store_true", help="renderitza les pàgines a PNG")
    parser.add_argument(
        "--figures", action="store_true", help="extreu les imatges incrustades"
    )
    parser.add_argument("--text", action="store_true", help="bolca el text de les pàgines")
    parser.add_argument(
        "--out", type=Path, default=None, help="directori de sortida per a --figures"
    )
    parser.add_argument(
        "--dpi", type=int, default=RENDER_DPI, help=f"resolució de --render (per defecte {RENDER_DPI})"
    )


def run(args) -> int:
    pdf: Path = args.pdf
    if not pdf.exists():
        print(f"No existeix: {pdf}", file=sys.stderr)
        return 2
    if not (args.render or args.figures or args.text):
        print("Cal indicar --render, --figures o --text.", file=sys.stderr)
        return 2

    try:
        total = page_count(pdf)
        pages = parse_pages(args.pages) if args.pages else list(range(1, total + 1))
        pages = [page for page in pages if page <= total]
        if not pages:
            print(f"El document només té {total} pàgines.", file=sys.stderr)
            return 2

        if args.render:
            for path in render(pdf, pages, args.dpi):
                print(path)
        if args.figures:
            out = args.out or (FIGURES_DIR / "extretes")
            created = figures(pdf, pages, out)
            if not created:
                print("Cap imatge incrustada a les pàgines indicades.")
            for path in created:
                print(path)
        if args.text:
            print(text(pdf, pages))
    except (ToolMissing, RuntimeError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
