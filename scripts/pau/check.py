"""Comprova un examen generat: estructura, procedència, figures i punts.

És la part verificable de la revisió d'un examen, la que no necessita criteri:
que compili, que sumi 10, que segueixi l'estructura oficial, que cada exercici
digui d'on surt, que les figures existeixin i que no repeteixi res d'un altre
examen. La part que sí que necessita criteri —que l'enunciat sigui fidel a
l'original i la solució a la pauta— la fa l'agent `pau-revisor`.

    python3 scripts/exams.py check exams/fisi-01.tex
    python3 scripts/exams.py check --all
    python3 scripts/exams.py check exams/fisi-01.tex --no-compile

Codi de sortida: 0 si tot va bé, 1 si hi ha problemes, 2 si els arguments no
tenen sentit.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from . import catalog, config, pdf as pdftools, select

#: «\\» seguit d'una lletra és un salt de línia i, tot seguit, el nom de la
#: comanda com a text pla: `\\textbf{a)}` s'imprimeix «textbfa)». Compila sense
#: queixar-se i només es veu mirant el PDF.
DOUBLE_BACKSLASH = re.compile(r"\\\\[a-zA-Z]+")

#: Cap número imprès pot dur punt decimal: en català va coma, i tota la classe
#: hi està muntada. Al `.tex` n'hi ha per tot arreu —dins de \num i de \SI, que
#: els converteixen—, així que buscar-ho al PDF és l'única manera de saber si
#: n'ha escapat cap.
PRINTED_DOT = re.compile(r"\d+\.\d+")

#: Un examen que compila però surt amb text fora del marge no serveix.
LOG_PATTERNS = {
    "Overfull": "text fora del marge",
    "procedencia-invalida": "identificador de procedència mal format",
    "Missing": "possible error de sintaxi",
}


def compile_exam(tex: Path) -> tuple[bool, str]:
    result = subprocess.run(
        ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", str(tex)],
        cwd=config.ROOT, capture_output=True, text=True,
    )
    return result.returncode == 0, result.stdout + result.stderr


#: `exam` numera els exercicis amb xifres romanes al fitxer auxiliar.
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6}


def points_per_question(stem: str) -> dict[int, float]:
    """Punts de cada exercici, del fitxer auxiliar.

    El total pot donar 10 amb els exercicis mal repartits: un de 2 i un de 3 se
    sumen igual. Els oficials valen tots 2,5.
    """
    aux = config.BUILD_DIR / f"{stem}.aux"
    if not aux.exists():
        return {}
    return {
        ROMAN[number]: float(value)
        for number, value in re.findall(
            r"\\gdef\\pointsofq@(\w+)\{([\d.]+)\}", aux.read_text(encoding="utf-8"))
        if number in ROMAN
    }


def total_points(stem: str) -> float | None:
    """Els punts els escriu `exam` al fitxer auxiliar; és la font fiable.

    Comptar-los del `.tex` no serveix: la classe suma els punts de la pregunta
    i els dels seus apartats, i aquest és precisament l'error que es busca.
    """
    aux = config.BUILD_DIR / f"{stem}.aux"
    if not aux.exists():
        return None
    match = re.search(r"\\gdef\\exam@numpoints\{([\d.]+)\}", aux.read_text(encoding="utf-8"))
    return float(match.group(1)) if match else None


def printed_dots(stem: str) -> list[str]:
    """Números impresos amb punt decimal, llegits del PDF compilat."""
    document = config.BUILD_DIR / f"{stem}.pdf"
    if not document.exists():
        return []
    try:
        pages = list(range(1, pdftools.page_count(document) + 1))
        text = pdftools.text(document, pages)
    except (pdftools.ToolMissing, RuntimeError):
        return []
    found = sorted(set(PRINTED_DOT.findall(text)))
    return [f"«{number}» surt imprès amb punt decimal; en català va coma "
            f"(\\num{{...}} o \\SI{{...}})" for number in found[:5]]


def log_warnings(stem: str) -> list[str]:
    log = config.BUILD_DIR / f"{stem}.log"
    if not log.exists():
        return []
    text = log.read_text(encoding="utf-8", errors="replace")
    found = []
    for line in text.splitlines():
        for needle, description in LOG_PATTERNS.items():
            if needle in line:
                found.append(f"{description}: {line.strip()[:110]}")
    return found


def questions_of(text: str) -> list[dict]:
    """Els exercicis del `.tex`, amb el seu bloc, procedència i opcions.

    Es mira només l'enunciat: el solucionari repeteix els mateixos exercicis i
    comptar-los dues vegades els faria semblar repetits.
    """
    body = re.search(r"\\begin\{preguntes\}(.*?)\\end\{preguntes\}", text, re.S)
    text = body.group(1) if body else text
    chunks = re.split(r"(?m)^\\question\b", text)[1:]
    found = []
    for chunk in chunks:
        ids = re.findall(r"\\(?:blocexercici|opcio|apartatbloc)\s*\[([^\]]+)\]", chunk)
        block = re.search(r"\\blocexercici\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}", chunk)
        found.append({
            "ids": [i.strip() for i in ids],
            "block_name": block.group(1) if block else None,
            "with_options": r"\begin{opcions}" in chunk,
            "with_fragment": r"\apartatbloc" in chunk,
            "figures": re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", chunk),
            "body": chunk,
        })
    return found


#: Formes escrites a mà que ara les posa la classe. Es prohibeixen perquè, si
#: no, cada examen n'inventa una i el solucionari acaba amb quatre maneres de
#: dir el mateix. Vegeu `docs/05-latex.md`.
LEGACY_SOLUTION_FORMS = {
    r"\\subsection\*\{Exercici": "encapçalament escrit a mà (fes servir \\solucio{<Bloc>})",
    r"\\(?:sub)?subsection\*\{Opció": "opció escrita a mà (fes servir \\solucioopcio)",
    r"\\paragraph\{Opció": "opció escrita a mà (fes servir \\solucioopcio)",
    r"\\textbf\{\\num\{[\d.]+\}\s*p\}": "puntuació escrita a mà (fes servir \\pauta{...})",
    # Qualsevol manera de titular un apartat que no sigui la de la classe.
    r"(?m)^\\(?:sub)*(?:paragraph|section)\*?\{[a-z0-9.]+\)\}":
        "apartat escrit a mà (fes servir \\solucioapartat{a})",
    r"(?m)^\\noindent\\text(?:bf|it)\{[a-z0-9.]+\)\}":
        "apartat escrit a mà (fes servir \\solucioapartat{a})",
    r"(?m)^\\(?:sub)*(?:paragraph|section)\*?\{Exercici":
        "encapçalament escrit a mà (fes servir \\solucio{<Bloc>})",
    r"Repartiment de punts": "repartiment escrit a mà (fes servir \\pautacorreccio{...})",
    r"\\emph\{(?:Pautes?|Criteris?) de correcció":
        "repartiment escrit a mà (fes servir \\pautacorreccio{...})",
    r"\\pauta\{([^}]*)\}\\pauta\{\1\}": "dues marques de punts seguides i iguals",
    # Marca de punts escrita com a text: no la troba qui busqui `\\pauta`. Ha de
    # començar pel número, perquè les pautes també diuen coses com «si s'omet
    # l'electró cal restar 0,5 p», que és una nota i no un pas.
    r"\\(?:emph|textit|textbf)\{[(\[]?\s*(?:\\num\{[\d.]+\}|\d+[,.]?\d*)\s*(?:p\b|punts?\b)[^}]{0,40}\}":
        "marca de punts dins d'un \\emph o \\textbf (fes servir \\pauta{...})",
}


def check_solutions(body: str, questions: int, subject: str) -> list[str]:
    """Que el solucionari segueixi les convencions de la classe.

    La forma de la puntuació la marca la pauta oficial i no és igual a les dues
    assignatures: les de física marquen cada pas i les de matemàtiques donen un
    bloc de «Pautes de correcció» en acabar cada exercici. Per això la
    comprovació depèn de l'assignatura.
    """
    problems: list[str] = []
    for pattern, description in LEGACY_SOLUTION_FORMS.items():
        if re.search(pattern, body):
            problems.append(f"solucionari: {description}")

    blocks = re.split(r"\\solucio\{", body)[1:]
    if len(blocks) != questions:
        problems.append(
            f"solucionari: {config.plural(len(blocks), 'exercici', 'exercicis')} "
            f"resolts i l'examen en té {questions}"
        )
    for index, block in enumerate(blocks, start=1):
        steps = len(re.findall(r"\\pauta\{", block))
        closing = len(re.findall(r"\\pautacorreccio\{", block))
        options = len(re.findall(r"\\solucioopcio\b", block))
        where = f"solucionari, exercici {index}"

        if not steps and not closing:
            problems.append(
                f"{where}: no reparteix els punts "
                f"(\\pauta{{...}} pas a pas, o \\pautacorreccio{{...}} al final)"
            )
            continue
        if subject == "fisi" and not steps:
            problems.append(
                f"{where}: les pautes de física marquen cada pas; falta \\pauta{{...}}"
            )
        if subject == "mate":
            wanted = max(1, options)
            if closing != wanted:
                detail = " (una per opció)" if options else ""
                problems.append(
                    f"{where}: té {closing} bloc{'s' if closing != 1 else ''} "
                    f"\\pautacorreccio i n'hi ha d'haver {wanted}{detail}; les "
                    f"pautes de matemàtiques detallen el repartiment en acabar "
                    f"cada exercici"
                )
    return problems


def subject_of(text: str) -> str | None:
    match = re.search(r"\\assignatura\{(\w+)\}", text)
    return match.group(1) if match else None


def check(tex: Path, *, compile_it: bool, elsewhere: dict[str, list[str]]) -> list[str]:
    problems: list[str] = []
    text = tex.read_text(encoding="utf-8")
    subject = subject_of(text)
    if subject not in config.SUBJECTS:
        return ["no diu de quina assignatura és (\\assignatura{fisi|mate})"]

    plan = config.EXAM_PLAN[subject]
    blocks = config.BLOCKS[subject]
    by_id = {e.id: e for e in select.pool(subject)}
    questions = questions_of(text)

    # --- Estructura oficial
    if len(questions) != len(plan["slots"]):
        problems.append(
            f"té {len(questions)} exercicis i l'estructura oficial en demana "
            f"{len(plan['slots'])}"
        )
    with_options = [i for i, q in enumerate(questions) if q["with_options"]]
    if len(with_options) != plan["options"]["count"]:
        problems.append(
            f"té {len(with_options)} exercicis amb opcions i n'hi ha d'haver "
            f"{plan['options']['count']}"
        )

    structure = select.slots_of(subject)
    for index, question in enumerate(questions):
        number = index + 1
        slot = structure[index] if index < len(structure) else None
        components = slot.components if slot else ()

        if not question["ids"]:
            problems.append(f"exercici {number}: no diu de quin examen surt "
                            f"(\\blocexercici[<id>] o \\opcio[<id>])")
        # Un exercici compost (el tercer de matemàtiques) es pot muntar de dues
        # maneres: amb dos exercicis del corpus, un per component, o amb un de
        # sol dels exàmens del 2025 endavant, que ja porten el fragment de
        # l'altre bloc a dins. En els dos casos l'apartat s'ha de marcar.
        composite = not question["with_options"] and len(components) > 1
        native = (
            composite and len(question["ids"]) == 1
            and (by_id[question["ids"][0]].year >= select.COMPOSITE_FROM
                 if question["ids"][0] in by_id else False)
        )
        wanted = 2 if question["with_options"] else len(components)
        if question["ids"] and len(question["ids"]) != wanted and not native:
            extra = ""
            if composite:
                extra = (f", o un de sol d'un examen del {select.COMPOSITE_FROM} "
                         f"endavant, que ja el porta compost")
            problems.append(
                f"exercici {number}: {len(question['ids'])} procedències i n'hi "
                f"ha d'haver {wanted}{extra}"
            )
        if composite and not question["with_fragment"]:
            problems.append(
                f"exercici {number}: és compost i l'apartat de l'altre bloc no "
                f"està marcat (\\apartatbloc[<id>]{{<Bloc>}})"
            )

        found_blocks = set()
        for position, identifier in enumerate(question["ids"]):
            exercise = by_id.get(identifier)
            if exercise is None:
                problems.append(f"exercici {number}: «{identifier}» no és al catàleg")
                continue
            found_blocks.add(exercise.block)
            if composite and not native and position < len(components):
                expected = components[position].blocks
            elif components:
                expected = components[0].blocks
            else:
                expected = ()
            if expected and exercise.block not in expected:
                names = ", ".join(blocks[b] for b in expected)
                problems.append(
                    f"exercici {number}: «{identifier}» és de {blocks[exercise.block]} "
                    f"i en aquesta posició hi va {names}"
                )
            for other in sorted(set(elsewhere.get(identifier, [])) - {tex.name}):
                problems.append(f"exercici {number}: «{identifier}» ja surt a {other}")

        # Dins d'un exercici amb opcions els apartats no sumen (els punts els
        # porta el \question), així que cada opció ha de valer l'exercici
        # sencer pel seu compte: si no, triar-ne una o l'altra canvia la nota.
        if question["with_options"]:
            for letter, option in zip("AB", re.split(r"\\opcio\b", question["body"])[1:]):
                got = sum(float(x) for x in
                          re.findall(r"\\puntsapartat\{([\d.]+)\}", option))
                if got and abs(got - config.POINTS_PER_QUESTION) > 0.001:
                    problems.append(
                        f"exercici {number}, opció {letter}: els apartats sumen "
                        f"{got:g} i l'exercici val {config.POINTS_PER_QUESTION:g}"
                    )

        if (question["with_options"] and plan["options"]["same_block"]
                and len(found_blocks) > 1):
            problems.append(
                f"exercici {number}: les dues opcions han de ser del mateix bloc "
                f"i són de {', '.join(sorted(blocks[b] for b in found_blocks))}"
            )

    # Dos exercicis diferents que comparteixen més d'un tema estan avaluant el
    # mateix dues vegades. Un de sol pot ser un concepte transversal
    # («energia-mecànica» surt a gravitació i a ones); dos ja no.
    topics = {}
    for _, _, exercise in catalog.exercises(subject):
        topics[exercise["id"]] = set(exercise.get("topics", []))
    covered = [set().union(*(topics.get(i, set()) for i in q["ids"])) if q["ids"] else set()
               for q in questions]
    for i in range(len(covered)):
        for j in range(i + 1, len(covered)):
            shared = covered[i] & covered[j]
            if len(shared) > 1:
                problems.append(
                    f"exercicis {i + 1} i {j + 1}: avaluen el mateix "
                    f"({', '.join(sorted(shared))})"
                )

    seen: set[str] = set()
    for index, question in enumerate(questions):
        for identifier in question["ids"]:
            if identifier in seen:
                problems.append(f"exercici {index + 1}: «{identifier}» ja surt en aquest examen")
            seen.add(identifier)

    # --- Figures del catàleg que s'han perdut pel camí
    for question in questions:
        for identifier in question["ids"]:
            exercise = by_id.get(identifier)
            if exercise and exercise.figures and not question["figures"]:
                problems.append(
                    f"«{identifier}» té figura al catàleg i no surt a l'examen: "
                    f"{', '.join(exercise.figures)}"
                )

    # Les figures del solucionari també compten: sense compilar ningú més les
    # mira, i amb `--no-compile` passarien.
    for figure in set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", text)):
        if not (config.FIGURES_DIR / figure).exists():
            problems.append(f"no existeix la figura {figure}")

    for match in set(DOUBLE_BACKSLASH.findall(text)):
        problems.append(
            f"«{match}»: barra doble davant d'una comanda; sortirà com a text pla"
        )

    # --- Solucionari
    solutions = re.search(r"\\begin\{solucionari\}(.*?)\\end\{solucionari\}", text, re.S)
    if solutions is None:
        problems.append("no té entorn `solucionari`")
    elif len(solutions.group(1).strip()) < 200:
        problems.append("l'entorn `solucionari` és buit o gairebé")
    else:
        problems.extend(check_solutions(solutions.group(1), len(questions), subject))

    # --- Compilació i punts
    if compile_it:
        ok, output = compile_exam(tex)
        if not ok:
            tail = "\n      ".join(output.strip().splitlines()[-6:])
            problems.append(f"no compila:\n      {tail}")
    points = total_points(tex.stem)
    if points is None:
        problems.append("no s'ha pogut llegir la puntuació total (falta compilar?)")
    elif abs(points - config.TOTAL_POINTS) > 0.001:
        problems.append(f"la puntuació total és {points}, i ha de ser {config.TOTAL_POINTS}")
    for number, value in sorted(points_per_question(tex.stem).items()):
        if abs(value - config.POINTS_PER_QUESTION) > 0.001:
            problems.append(
                f"exercici {number}: val {value:g} punts i n'ha de valer "
                f"{config.POINTS_PER_QUESTION:g}"
            )
    problems.extend(log_warnings(tex.stem))
    if compile_it:
        problems.extend(printed_dots(tex.stem))

    return problems


# --- Línia d'ordres --------------------------------------------------------


def add_arguments(parser) -> None:
    parser.add_argument("exams", nargs="*", type=Path, help="fitxers .tex a comprovar")
    parser.add_argument("--all", action="store_true", help="comprova tots els exàmens generats")
    parser.add_argument(
        "--no-compile", action="store_true",
        help="no cridis latexmk; comprova només el que es pot llegir del fitxer",
    )


def run(args) -> int:
    if args.all:
        targets = select.exam_files()
        if not targets:
            print(f"Encara no hi ha cap examen a {config.EXAMS_DIR.name}/. "
                  f"Fes-ne un amb `/pau-create`.")
            return 0
    else:
        targets = list(args.exams)
        if not targets:
            print("Cal indicar un examen o --all.", file=sys.stderr)
            return 2

    elsewhere = select.used_ids()
    bad = 0
    for tex in targets:
        if not tex.exists():
            print(f"{tex}: no existeix")
            bad += 1
            continue
        problems = check(tex, compile_it=not args.no_compile, elsewhere=elsewhere)
        if problems:
            bad += 1
            print(f"\n{tex}:")
            for problem in problems:
                print(f"  - {problem}")
        else:
            print(f"{tex}: correcte")

    if bad:
        print(f"\n{bad} de {config.plural(len(targets), 'examen', 'exàmens')} amb problemes.")
        return 1
    print(f"\n{config.plural(len(targets), 'examen', 'exàmens')}, tots correctes.")
    return 0
