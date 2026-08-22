"""Catàleg d'exercicis de les PAU: consulta, validació i estat de cobertura.

El catàleg és el registre escrit que deixen els agents de classificació i de
dificultat perquè la feina no s'hagi de repetir. Hi ha un fitxer JSON per cada
PDF d'enunciat del corpus:

    data/catalog/<assignatura>/<nom-del-pdf>.json

Els agents escriuen el JSON de classificació; aquí es comprova que sigui
correcte i s'hi fan consultes. L'única escriptura que fa aquest mòdul és
`--set-difficulty`, que és un camí estret i validat perquè diversos agents
puguin puntuar blocs diferents en paral·lel sense trepitjar-se: els blocs no
coincideixen amb els fitxers, i un mateix JSON conté exercicis de blocs
diferents.

    python3 scripts/exams.py catalog --status
    python3 scripts/exams.py catalog --pending
    python3 scripts/exams.py catalog --validate
    python3 scripts/exams.py catalog --list -s fisi --block camp-gravitatori
"""

from __future__ import annotations

import difflib
import fcntl
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from . import config

#: Camps obligatoris de cada fitxer del catàleg.
FILE_FIELDS = ("source", "subject", "year", "convocation", "series", "format", "exercises")

#: Camps obligatoris de cada exercici.
EXERCISE_FIELDS = ("id", "number", "block", "title", "statement_pages", "points")


def catalog_files(subject: str | None = None) -> list[Path]:
    root = config.CATALOG_DIR
    if not root.exists():
        return []
    pattern = f"{subject}/*.json" if subject else "*/*.json"
    return sorted(root.glob(pattern))


def load(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def exercises(subject: str | None = None):
    """Itera (fitxer, entrada, exercici) sobre tot el catàleg."""
    for path in catalog_files(subject):
        try:
            entry = load(path)
        except json.JSONDecodeError:
            continue
        for exercise in entry.get("exercises", []):
            yield path, entry, exercise


def source_pdfs(subject: str | None = None) -> list[Path]:
    """PDF d'enunciat del corpus, que són els que cal catalogar."""
    subjects = [subject] if subject else sorted(config.SUBJECTS)
    found: list[Path] = []
    for code in subjects:
        base = config.PDFS_DIR / code
        if base.exists():
            found.extend(sorted(base.glob("*/*l.pdf")) + sorted(base.glob("*/*l_tei.pdf")))
    return found


def catalog_path_for(pdf: Path) -> Path:
    return config.CATALOG_DIR / pdf.parent.parent.name / f"{pdf.stem}.json"


def validate(path: Path) -> list[str]:
    """Retorna la llista de problemes trobats en un fitxer del catàleg."""
    problems: list[str] = []
    try:
        entry = load(path)
    except json.JSONDecodeError as error:
        return [f"JSON invàlid: {error}"]

    for field in FILE_FIELDS:
        if field not in entry:
            problems.append(f"falta el camp «{field}»")
    subject = entry.get("subject")
    if subject not in config.SUBJECTS:
        problems.append(f"assignatura desconeguda: {subject!r}")
    if not isinstance(entry.get("exercises"), list) or not entry.get("exercises"):
        problems.append("«exercises» ha de ser una llista no buida")
        return problems

    blocks = config.BLOCKS.get(subject, {})
    seen: set[str] = set()
    for index, exercise in enumerate(entry["exercises"], start=1):
        label = f"exercici #{index}"
        for field in EXERCISE_FIELDS:
            if field not in exercise:
                problems.append(f"{label}: falta el camp «{field}»")
        identifier = exercise.get("id")
        if identifier in seen:
            problems.append(f"{label}: identificador repetit «{identifier}»")
        seen.add(identifier)
        if exercise.get("block") not in blocks:
            problems.append(f"{label}: bloc desconegut «{exercise.get('block')}»")
        pages = exercise.get("statement_pages")
        if not isinstance(pages, list) or not all(isinstance(p, int) for p in pages):
            problems.append(f"{label}: «statement_pages» ha de ser una llista d'enters")
        difficulty = exercise.get("difficulty")
        if difficulty is not None and not (isinstance(difficulty, int) and 1 <= difficulty <= 10):
            problems.append(f"{label}: dificultat fora de rang (1-10): {difficulty!r}")
    return problems


def pdf_series(pdf: Path) -> set[int]:
    """Sèries que conté el PDF, llegides de les seves portades.

    Un PDF pot contenir més d'un examen: les convocatòries de juny del format
    antic porten dues sèries en un sol fitxer de 32 pàgines. La sèrie és un fet
    verificable i no s'ha de donar per suposada.
    """
    try:
        text = subprocess.run(
            ["pdftotext", str(pdf), "-"],
            capture_output=True, text=True, check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return set()
    return {int(n) for n in re.findall(r"S[eè]rie\s*(\d+)", text, re.IGNORECASE)}


def catalog_series(entry: dict) -> set[int]:
    """Sèries que el catàleg registra per a una entrada.

    Surten del camp `series` de cada exercici si n'hi ha, i si no del seu `id`,
    que segueix el format `<assig>-<any>-<conv>-s<serie>-e<num>`.
    """
    found = set()
    for exercise in entry.get("exercises", []):
        if isinstance(exercise.get("series"), int):
            found.add(exercise["series"])
            continue
        match = re.search(r"-s(\d+)-", str(exercise.get("id", "")))
        if match:
            found.add(int(match.group(1)))
    if not found and isinstance(entry.get("series"), int):
        found.add(entry["series"])
    return found


def check_sources(subject: str | None) -> int:
    """Contrasta el catàleg amb el disc: PDF, sèries, cobertura i figures."""
    problems = 0
    for path in catalog_files(subject):
        try:
            entry = load(path)
        except json.JSONDecodeError:
            continue

        for field in ("source", "solutions_source"):
            target = entry.get(field)
            if target and not (config.ROOT / target).exists():
                print(f"{path.name}: «{field}» apunta a un fitxer inexistent: {target}")
                problems += 1

        source = config.ROOT / entry.get("source", "")
        if not source.exists():
            continue

        in_pdf = pdf_series(source)
        if not in_pdf:
            continue
        in_catalog = catalog_series(entry)

        missing = in_pdf - in_catalog
        if missing:
            print(
                f"{path.name}: el PDF conté les sèries "
                f"{', '.join(map(str, sorted(in_pdf)))} i el catàleg no registra "
                f"cap exercici de la {', '.join(map(str, sorted(missing)))}"
            )
            problems += 1

        unknown = in_catalog - in_pdf
        if unknown:
            print(
                f"{path.name}: el catàleg registra la sèrie "
                f"{', '.join(map(str, sorted(unknown)))}, que no surt al PDF"
            )
            problems += 1

    # Un exercici amb una figura que no és al disc no es pot fer servir: el
    # LaTeX no compilaria.
    missing_figures = 0
    for _, _, exercise in exercises(subject):
        for figure in exercise.get("figures", []):
            if not (config.FIGURES_DIR / figure).exists():
                missing_figures += 1
                if missing_figures <= 10:
                    print(f"{exercise['id']}: falta la figura {figure}")
    if missing_figures > 10:
        print(f"... i {missing_figures - 10} figures més.")
    problems += missing_figures

    if problems:
        plural = "discrepàncies" if problems != 1 else "discrepància"
        print(f"\n{problems} {plural} amb els PDF d'origen.")
        if missing_figures:
            print("Les figures s'extreuen dels PDF en catalogar; si el catàleg hi és "
                  "i les figures no, torna a executar `/pau-rank` sobre els fitxers "
                  "afectats o esborra'n el JSON perquè es tornin a catalogar.")
        return 1
    print("El catàleg quadra amb els PDF d'origen.")
    return 0



def set_difficulty(identifier: str, value: int, rationale: str) -> int:
    """Assigna la dificultat d'un exercici sense tocar cap altre camp.

    Fa el cicle llegir-modificar-escriure amb el fitxer bloquejat, de manera
    que dos agents que puntuïn blocs diferents del mateix JSON no es perdin
    els canvis l'un de l'altre.
    """
    if not 1 <= value <= 10:
        print(f"La dificultat ha de ser entre 1 i 10, no {value}.", file=sys.stderr)
        return 2
    if not rationale.strip():
        print("Cal un raonament: --rationale.", file=sys.stderr)
        return 2

    for path in catalog_files():
        with path.open("r+", encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                entry = json.load(handle)
                for exercise in entry.get("exercises", []):
                    if exercise.get("id") != identifier:
                        continue
                    exercise["difficulty"] = value
                    exercise["difficulty_rationale"] = rationale.strip()
                    handle.seek(0)
                    handle.truncate()
                    json.dump(entry, handle, ensure_ascii=False, indent=2)
                    handle.write("\n")
                    # El buffer es buida ABANS d'alliberar el pany: si no, un
                    # altre procés el pot agafar i llegir el fitxer truncat.
                    handle.flush()
                    os.fsync(handle.fileno())
                    print(f"{identifier}: dificultat {value} ({path.name})")
                    return 0
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)

    print(f"No s'ha trobat cap exercici amb id «{identifier}».", file=sys.stderr)
    return 1


# --- Informes --------------------------------------------------------------


def report_status(subject: str | None) -> None:
    from . import select  # import local: `select` ja importa aquest mòdul

    pdfs = source_pdfs(subject)
    done = [pdf for pdf in pdfs if catalog_path_for(pdf).exists()]
    total_exercises = rated = 0
    for _, _, exercise in exercises(subject):
        total_exercises += 1
        rated += exercise.get("difficulty") is not None

    print(f"PDF d'enunciat al corpus : {len(pdfs)}")
    print(f"Catalogats               : {len(done)}")
    print(f"Exercicis registrats     : {total_exercises}")
    print(f"  amb dificultat         : {rated}")
    print(f"  sense dificultat       : {total_exercises - rated}")

    for code in ([subject] if subject else sorted(config.SUBJECTS)):
        counts: dict[str, int] = {block: 0 for block in config.BLOCKS[code]}
        for _, _, exercise in exercises(code):
            if exercise.get("block") in counts:
                counts[exercise["block"]] += 1
        used = set(select.used_ids())
        free: dict[str, int] = {block: 0 for block in config.BLOCKS[code]}
        for _, _, exercise in exercises(code):
            if exercise.get("block") in free and exercise.get("id") not in used:
                free[exercise["block"]] += 1

        print(f"\n{config.SUBJECTS[code]}:")
        for block, count in counts.items():
            print(f"  {config.BLOCKS[code][block]:<52} {count:>3}  "
                  f"({free[block]} sense fer servir)")

        # Cada examen gasta com a mínim un exercici de cada bloc, així que el
        # bloc més buit és el sostre. És una cota superior: un exercici amb
        # opcions en gasta dos.
        if any(counts.values()):
            limitant = min(free, key=lambda b: free[b])
            print(f"  → com a molt {config.plural(free[limitant], 'examen', 'exàmens')} "
                  f"més sense repetir; limita {config.BLOCKS[code][limitant]}")


def report_pending(subject: str | None) -> None:
    sources = source_pdfs(subject)
    if not sources:
        print("El corpus és buit: no hi ha cap PDF a "
              f"{config.PDFS_DIR.relative_to(config.ROOT)}/. Fes `/pau-init`.")
        return

    missing = [pdf for pdf in sources if not catalog_path_for(pdf).exists()]
    print(f"Per catalogar ({len(missing)}):")
    for pdf in missing:
        print(f"  {pdf}")

    # Agrupats per bloc, i no per fitxer, perquè la dificultat es reparteix per
    # bloc: així es veu d'un cop quins agents `pau-dificultat` cal llançar. En
    # ampliar el corpus, això sol ser un subconjunt petit.
    unrated: dict[tuple[str, str], list[str]] = {}
    for _, entry, exercise in exercises(subject):
        if exercise.get("difficulty") is None:
            key = (entry.get("subject", ""), exercise.get("block", "?"))
            unrated.setdefault(key, []).append(exercise["id"])

    total = sum(len(ids) for ids in unrated.values())
    print(f"\nSense puntuació de dificultat ({total}):")
    for (code, block), ids in sorted(unrated.items()):
        name = config.BLOCKS.get(code, {}).get(block, block)
        print(f"  {config.subject_of(code)} / {name}  "
              f"({config.plural(len(ids), 'exercici', 'exercicis')})")
        print(f"    {', '.join(sorted(ids))}")
    if unrated:
        print(f"\n  → cal un agent `pau-dificultat` per bloc, "
              f"{config.plural(len(unrated), 'bloc', 'blocs')} en total.")

    if not missing and not unrated:
        print("\nTot el corpus està classificat i puntuat.")


def report_validate(subject: str | None) -> int:
    files = catalog_files(subject)
    if not files:
        print("El catàleg és buit.")
        return 0
    bad = 0
    for path in files:
        problems = validate(path)
        if problems:
            bad += 1
            print(f"\n{path}:")
            for problem in problems:
                print(f"  - {problem}")
    if bad:
        print(f"\n{bad} de {config.plural(len(files), 'fitxer')} amb problemes.")
        return 1
    print(f"{config.plural(len(files), 'fitxer')}, tots correctes.")
    return 0


def report_list(subject: str | None, block: str | None, max_difficulty: int | None) -> None:
    rows = []
    for _, entry, exercise in exercises(subject):
        if block and exercise.get("block") != block:
            continue
        difficulty = exercise.get("difficulty")
        if max_difficulty is not None and (difficulty is None or difficulty > max_difficulty):
            continue
        rows.append((difficulty or 0, exercise, entry))
    rows.sort(key=lambda row: row[0])

    for difficulty, exercise, entry in rows:
        mark = str(difficulty) if difficulty else "-"
        option = f" opció {exercise['option']}" if exercise.get("option") else ""
        # La sèrie surt de l'identificador: un PDF pot contenir dos exàmens i
        # el camp `series` del fitxer només en descriu el primer.
        match = re.search(r"-s(\d+)-", str(exercise.get("id", "")))
        series = match.group(1) if match else entry.get("series", "?")
        print(
            f"  [{mark:>2}] {exercise['id']:<28} {entry['year']} "
            f"{config.CONVOCATIONS[entry['convocation']]:<9} s{series}"
            f"{option}  {exercise.get('title', '')}"
        )
    print(f"\n{config.plural(len(rows), 'exercici', 'exercicis')}.")



def report_stats(subject: str | None) -> None:
    """Distribució de dificultat per bloc.

    Serveix per detectar la patologia típica de la fase de puntuació: un bloc
    on tot queda entre 5 i 7 no s'ha puntuat, s'ha arrodonit. Sense recorregut
    no es pot demanar un examen fàcil ni un de difícil.
    """
    for code in ([subject] if subject else sorted(config.SUBJECTS)):
        print(f"\n{config.SUBJECTS[code]}")
        for block, name in config.BLOCKS[code].items():
            marks = [
                exercise["difficulty"]
                for _, _, exercise in exercises(code)
                if exercise.get("block") == block and exercise.get("difficulty") is not None
            ]
            if not marks:
                print(f"  {name:<52} sense puntuar")
                continue
            histogram = "".join(
                "▁▂▃▄▅▆▇█"[min(7, marks.count(value))] if marks.count(value) else "·"
                for value in range(1, 11)
            )
            print(
                f"  {name:<52} {len(marks):>3} ex.  {min(marks)}-{max(marks)}  "
                f"mitjana {sum(marks) / len(marks):.1f}  {histogram}"
            )
    print("\n(l'histograma va de l'1 al 10 d'esquerra a dreta)")


def report_topics(subject: str | None, threshold: float) -> None:
    """Vocabulari de `topics` amb recompte, i parells sospitosos de ser el mateix.

    Diversos agents cataloguen en paral·lel i encunyen sinònims sense saber-ho
    (`velocitat-escapament` i `velocitat-descapament`). Seleccionar exercicis
    per tema només funciona si el vocabulari és consistent.
    """
    counts: dict[str, int] = {}
    where: dict[str, set[str]] = {}
    for path, _, exercise in exercises(subject):
        for topic in exercise.get("topics", []):
            counts[topic] = counts.get(topic, 0) + 1
            where.setdefault(topic, set()).add(path.name)

    for topic in sorted(counts, key=lambda t: (-counts[t], t)):
        print(f"  {counts[topic]:>3}  {topic}")
    print(f"\n{len(counts)} etiquetes, {sum(counts.values())} usos.")

    names = sorted(counts)
    pairs = [
        (a, b)
        for i, a in enumerate(names)
        for b in names[i + 1:]
        if difflib.SequenceMatcher(None, a, b).ratio() >= threshold
    ]
    if not pairs:
        print("\nCap parell sospitós de duplicat.")
        return
    print(f"\nParells sospitosos de ser la mateixa etiqueta ({len(pairs)}):")
    for a, b in pairs:
        print(f"  {a} ({counts[a]})  ~  {b} ({counts[b]})")
        print(f"      {', '.join(sorted(where[a]))}")
        print(f"      {', '.join(sorted(where[b]))}")


# --- Línia d'ordres --------------------------------------------------------


def add_arguments(parser) -> None:
    parser.add_argument(
        "-s", "--subject", choices=sorted(config.SUBJECTS), help="limita a una assignatura"
    )
    parser.add_argument("--status", action="store_true", help="cobertura del catàleg")
    parser.add_argument(
        "--pending", action="store_true", help="què queda per catalogar i per puntuar"
    )
    parser.add_argument("--validate", action="store_true", help="comprova l'esquema dels fitxers")
    parser.add_argument(
        "--check-sources",
        action="store_true",
        help="contrasta el catàleg amb el disc: PDF, sèries i figures",
    )
    parser.add_argument("--list", action="store_true", help="llista exercicis")
    parser.add_argument(
        "--stats", action="store_true", help="distribució de dificultat per bloc"
    )
    parser.add_argument(
        "--topics", action="store_true", help="vocabulari de temes i possibles duplicats"
    )
    parser.add_argument(
        "--similarity",
        type=float,
        default=0.82,
        help="llindar per considerar dues etiquetes duplicades (per defecte 0.82)",
    )
    parser.add_argument("--block", help="filtra per bloc de sabers")
    parser.add_argument(
        "--max-difficulty", type=int, help="només exercicis amb dificultat igual o inferior"
    )
    parser.add_argument(
        "--set-difficulty",
        nargs=2,
        metavar=("ID", "VALOR"),
        help="assigna la dificultat (1-10) d'un exercici; requereix --rationale",
    )
    parser.add_argument("--rationale", default="", help="raonament de --set-difficulty")


def run(args) -> int:
    if args.block:
        known = {block for blocks in config.BLOCKS.values() for block in blocks}
        if args.block not in known:
            print(f"Bloc desconegut: {args.block}. Coneguts: {', '.join(sorted(known))}",
                  file=sys.stderr)
            return 2

    if args.set_difficulty:
        identifier, raw = args.set_difficulty
        try:
            value = int(raw)
        except ValueError:
            print(f"La dificultat ha de ser un enter, no «{raw}».", file=sys.stderr)
            return 2
        return set_difficulty(identifier, value, args.rationale)
    if args.check_sources:
        return check_sources(args.subject)
    if args.validate:
        return report_validate(args.subject)
    if args.pending:
        report_pending(args.subject)
    elif args.stats:
        report_stats(args.subject)
    elif args.topics:
        report_topics(args.subject, args.similarity)
    elif args.list:
        report_list(args.subject, args.block, args.max_difficulty)
    else:
        report_status(args.subject)
    return 0
