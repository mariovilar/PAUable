"""Tria els exercicis d'un examen nou, o el recanvi d'un exercici concret.

Aquesta ordre fa la part de la selecció que no necessita criteri: llegeix el
catàleg, aplica l'estructura oficial de la prova (`EXAM_PLAN` a `config.py`),
descarta el que ja ha sortit en exàmens anteriors i busca la combinació que més
s'acosta al nivell demanat. És determinista i reproduïble amb `--seed`.

    python3 scripts/exams.py select -s fisi --level 6
    python3 scripts/exams.py select -s mate --level 8 --json
    python3 scripts/exams.py select --used
    python3 scripts/exams.py select --replace exams/mate-01.tex --question 3

Codis de sortida: 0 si la tria és possible, 3 si cal relaxar els requisits (i
llavors explica què falla i quines són les opcions), 2 si els arguments no
tenen sentit.
"""

from __future__ import annotations

import json
import random
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from . import catalog, config

#: Diferència màxima de dificultat entre les dues opcions d'un exercici: si una
#: és molt més fàcil que l'altra, triar-la deixa de ser una decisió acadèmica.
MAX_OPTION_GAP = 2

#: Marge per defecte entre el nivell demanat i el de l'examen que en surt.
DEFAULT_TOLERANCE = 0.75

#: Intents de construcció aleatòria: barats, i milloren molt el resultat
#: d'una sola passada voraç.
ATTEMPTS = 400

#: Recorregut de dificultat dins d'un examen: com les proves oficials, ha de
#: tenir un exercici assequible i un d'exigent. Els desplaçaments sumen zero,
#: de manera que la mitjana no es mou.
SPREAD = 1.5

#: Primer any en què el tercer exercici de matemàtiques ja ve compost a
#: l'original: un sol exercici amb els seus 1,5 punts de probabilitat i el seu
#: apartat d'un altre bloc. Abans d'aquest any s'ha de muntar amb dos exercicis.
#:
#: És una afirmació concreta sobre una cosa concreta, i no un «format» de la
#: prova: les PAU han tingut més d'una estructura i el projecte no les coneix
#: totes. Vegeu data/info/README.md.
COMPOSITE_FROM = 2025

#: Sostre de combinacions per exercici: les parelles d'opcions i els components
#: compostos creixen com el producte dels seus pous.
MAX_CANDIDATES = 3000


@dataclass(frozen=True)
class Exercise:
    """Un exercici del catàleg, amb tot el que necessita qui l'ha d'escriure."""

    id: str
    subject: str
    block: str
    number: int
    option: str | None
    title: str
    summary: str
    difficulty: int
    year: int
    convocation: str
    series: int | None
    source: str
    statement_pages: list[int]
    solutions_source: str
    solution_pages: list[int]
    figures: list[str]
    parts: list[dict]
    topics: tuple[str, ...]

    def as_dict(self) -> dict:
        data = self.__dict__.copy()
        data["block_name"] = config.BLOCKS[self.subject][self.block]
        return data

    def label(self) -> str:
        return f"{self.id} [dif. {self.difficulty}] {self.title}"

    def has_part_worth(self, points: float, margin: float = 0.25) -> bool:
        """Si té un apartat que ja val, aproximadament, els punts demanats.

        Serveix per triar el fragment complementari del tercer exercici de
        matemàtiques: un apartat que a l'original ja valia 1 punt costa a
        l'alumne el temps que li ha de costar.
        """
        return any(
            abs(float(part.get("points", 0)) - points) <= margin for part in self.parts
        )


@dataclass(frozen=True)
class Component:
    """Un tros d'exercici: d'on pot sortir i quants punts val."""

    blocks: tuple[str, ...]
    points: float
    role: str


@dataclass(frozen=True)
class Pick:
    """Una tria completa per a un exercici de la prova."""

    exercises: tuple[Exercise, ...]
    components: tuple[Component, ...]
    kind: str  # "simple", "opcions" o "compost"
    difficulty: float

    @property
    def ids(self) -> set[str]:
        return {e.id for e in self.exercises}


@dataclass
class Slot:
    """Un exercici de la prova: de què pot ser i com està format."""

    index: int
    components: tuple[Component, ...]
    with_options: bool
    picked: Pick | None = None

    @property
    def number(self) -> int:
        return self.index + 1

    @property
    def blocks(self) -> list[str]:
        return [block for component in self.components for block in component.blocks]

    @property
    def kind(self) -> str:
        if self.with_options:
            return "opcions"
        return "compost" if len(self.components) > 1 else "simple"


class Shortfall(Exception):
    """El catàleg no permet complir els requisits tal com s'han demanat.

    Porta el motiu i les sortides possibles perquè qui la reculli ho pugui
    plantejar a l'usuari: la decisió de relaxar un requisit és seva.
    """

    def __init__(self, reason: str, options: list[str]):
        super().__init__(reason)
        self.reason = reason
        self.options = options


# --- Lectura del catàleg ---------------------------------------------------


def _punts(value: float) -> str:
    text = f"{value:g}".replace(".", ",")
    return f"{text} punt" if abs(value - 1) < 1e-9 else f"{text} punts"


def _de(name: str) -> str:
    """«de Probabilitat», però «d'Àlgebra»."""
    return f"d'{name}" if name[:1].upper() in tuple("AEIOUÀÈÉÍÒÓÚ") else f"de {name}"


def _series_of(exercise: dict, entry: dict) -> int | None:
    """La sèrie surt de l'identificador: un PDF pot contenir dos exàmens."""
    match = re.search(r"-s(\d+)-", str(exercise.get("id", "")))
    if match:
        return int(match.group(1))
    value = entry.get("series")
    return value if isinstance(value, int) else None


def pool(subject: str) -> list[Exercise]:
    """Tots els exercicis puntuats d'una assignatura."""
    found: list[Exercise] = []
    for _, entry, exercise in catalog.exercises(subject):
        if exercise.get("difficulty") is None:
            continue
        found.append(
            Exercise(
                id=exercise["id"],
                subject=subject,
                block=exercise["block"],
                number=exercise.get("number", 0),
                option=exercise.get("option"),
                title=exercise.get("title", ""),
                summary=exercise.get("summary", ""),
                difficulty=int(exercise["difficulty"]),
                year=entry.get("year", 0),
                convocation=entry.get("convocation", ""),
                series=_series_of(exercise, entry),
                source=entry.get("source", ""),
                statement_pages=exercise.get("statement_pages", []),
                solutions_source=entry.get("solutions_source", ""),
                solution_pages=exercise.get("solution_pages", []),
                figures=exercise.get("figures", []),
                parts=exercise.get("parts", []),
                topics=tuple(exercise.get("topics", [])),
            )
        )
    return found


def readable(exercise: Exercise) -> bool:
    """Si els PDF d'aquest exercici són al disc.

    El catàleg pot sobreviure al corpus —s'esborra data/pdfs/ i el catàleg hi
    continua sent—, i triar un exercici que ningú podrà obrir no serveix.
    """
    return all(
        (config.ROOT / path).exists()
        for path in (exercise.source, exercise.solutions_source) if path
    )


def _no_corpus() -> Shortfall:
    return Shortfall(
        "el catàleg hi és però els PDF de les PAU no són al disc",
        ["executa `/pau-init` per baixar el corpus"],
    )


def exam_files() -> list[Path]:
    """Els exàmens ja generats, que són el registre del que s'ha fet servir."""
    return sorted(config.EXAMS_DIR.glob("*.tex")) if config.EXAMS_DIR.exists() else []


def used_ids() -> dict[str, list[str]]:
    """Identificador -> exàmens on ha sortit.

    Es llegeix dels `.tex` i no d'un registre a part, que es podria
    desincronitzar: si l'exercici és a l'examen, hi és amb el seu identificador.
    """
    pattern = re.compile(r"\\(?:blocexercici|opcio|apartatbloc)\s*\[([^\]]+)\]")
    found: dict[str, list[str]] = {}
    for path in exam_files():
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for identifier in pattern.findall(text):
            found.setdefault(identifier.strip(), []).append(path.name)
    return found


# --- Estructura de la prova ------------------------------------------------


def _components(spec: dict) -> tuple[Component, ...]:
    if "composite" in spec:
        return tuple(
            Component(tuple(part["blocks"]), float(part["points"]), part.get("role", ""))
            for part in spec["composite"]
        )
    return (
        Component(tuple(spec["blocks"]), config.POINTS_PER_QUESTION, "principal"),
    )


def slots_of(subject: str, rng: random.Random | None = None) -> list[Slot]:
    plan = config.EXAM_PLAN[subject]
    options = plan["options"]
    indices = options["slots"]
    if indices is None:
        # Quins exercicis porten opcions no està predefinit a l'original:
        # varia entre sèries, així que aquí també.
        picker = rng or random.Random(0)
        indices = picker.sample(range(len(plan["slots"])), options["count"])
    return [
        Slot(
            index=i,
            components=_components(spec),
            with_options=i in set(indices),
        )
        for i, spec in enumerate(plan["slots"])
    ]


def _difficulty_of(exercises, components) -> float:
    """Mitjana ponderada pels punts de cada component."""
    total = sum(c.points for c in components)
    return sum(e.difficulty * c.points for e, c in zip(exercises, components)) / total


def candidates(slot: Slot, available: list[Exercise], same_block: bool,
               rng: random.Random | None = None) -> list[Pick]:
    """Totes les tries possibles per a un exercici de la prova.

    Un exercici simple és un exercici del catàleg; un amb opcions, dues
    alternatives senceres de dificultat comparable; un de compost, un exercici
    per component.
    """
    if slot.with_options:
        component = slot.components[0]
        fitting = [e for e in available if e.block in component.blocks]
        picks = []
        for i, first in enumerate(fitting):
            for second in fitting[i + 1:]:
                if same_block and first.block != second.block:
                    continue
                if abs(first.difficulty - second.difficulty) > MAX_OPTION_GAP:
                    continue
                pair = (first, second)
                picks.append(Pick(
                    pair, (component, component), "opcions",
                    (first.difficulty + second.difficulty) / 2,
                ))
        return _cap(picks, rng)

    if len(slot.components) == 1:
        component = slot.components[0]
        return [
            Pick((e,), (component,), "simple", float(e.difficulty))
            for e in available if e.block in component.blocks
        ]

    pools = [
        [e for e in available if e.block in component.blocks]
        for component in slot.components
    ]
    picks = []
    for first in pools[0]:
        for second in pools[1]:
            if first.id == second.id:
                continue
            picks.append(Pick(
                (first, second), slot.components, "compost",
                _difficulty_of((first, second), slot.components),
            ))
    return _cap(picks, rng)


def _cap(picks: list[Pick], rng: random.Random | None) -> list[Pick]:
    """Retalla una llista de combinacions massa gran, sense esbiaixar-la."""
    if len(picks) <= MAX_CANDIDATES:
        return picks
    return (rng or random.Random(0)).sample(picks, MAX_CANDIDATES)


# --- Construcció de la tria ------------------------------------------------


def _targets(count: int, level: float, rng: random.Random) -> list[float]:
    """Nivell que es demana a cada exercici: repartits al voltant de la mitjana."""
    if count == 1:
        return [level]
    step = 2 * SPREAD / (count - 1)
    offsets = [-SPREAD + i * step for i in range(count)]
    rng.shuffle(offsets)
    return [min(10.0, max(1.0, level + offset)) for offset in offsets]


def _cost(pick: Pick, level: float, chosen: list[Exercise]) -> float:
    """Com de bé encaixa una tria: nivell, context variat i forma de l'exercici."""
    penalty = 0.0
    sources = {e.source for e in chosen}
    years = {e.year for e in chosen}
    # Temes que ja cobreix la resta de l'examen. Els de la mateixa tria no
    # compten: les dues opcions d'un exercici han de ser semblants a posta.
    covered = {topic for e in chosen for topic in e.topics}

    for exercise in pick.exercises:
        if exercise.source in sources:
            penalty += 1.0
        elif exercise.year in years:
            penalty += 0.25
        penalty += 0.6 * len(covered & set(exercise.topics))
    if pick.kind == "opcions":
        penalty += 0.5 * abs(pick.exercises[0].difficulty - pick.exercises[1].difficulty)
    if pick.kind == "compost":
        # El fragment complementari val més si a l'original ja valia el mateix.
        for exercise, component in zip(pick.exercises, pick.components):
            if component.points < config.POINTS_PER_QUESTION:
                penalty += 0.0 if exercise.has_part_worth(component.points) else 0.5
    return abs(pick.difficulty - level) + penalty


def _build(slots: list[Slot], by_slot: dict[int, list[Pick]], level: float,
           rng: random.Random) -> tuple[dict[int, Pick], float]:
    """Una construcció voraç amb una mica d'atzar, per poder-ne provar moltes."""
    taken: set[str] = set()
    chosen: list[Exercise] = []
    result: dict[int, Pick] = {}
    targets = dict(zip(range(len(slots)), _targets(len(slots), level, rng)))

    for slot in sorted(slots, key=lambda s: rng.random()):
        free = [pick for pick in by_slot[slot.index] if not pick.ids & taken]
        if not free:
            # Un altre exercici de la prova s'ha endut els candidats: `build_exam`
            # ja ha comprovat que n'hi havia. Es descarta i se'n prova una altra.
            raise Shortfall(f"l'exercici {slot.number} s'ha quedat sense candidats", [])
        target = targets[slot.index]
        free.sort(key=lambda pick: _cost(pick, target, chosen))
        # Entre les millors, a l'atzar: dues llavors donen exàmens diferents.
        pick = rng.choice(free[: max(1, min(4, len(free)))])
        result[slot.index] = pick
        taken |= pick.ids
        chosen.extend(pick.exercises)

    mean = sum(pick.difficulty for pick in result.values()) / len(result)
    return result, mean


def build_exam(subject: str, level: float, *, tolerance: float, seed: int,
               allow_repeats: bool, exclude: set[str]) -> tuple[list[Slot], dict]:
    """Munta la llista d'exercicis d'un examen, o explica per què no es pot."""
    rng = random.Random(seed)
    everything = pool(subject)
    if not everything:
        # Sense corpus el pas que toca és baixar-lo, no rankejar-lo.
        pending = "`/pau-init` per baixar el corpus, i després `/pau-rank`" \
            if not any(config.PDFS_DIR.rglob("*.pdf")) else "`/pau-rank`"
        raise Shortfall(
            f"el catàleg de {config.subject_of(subject)} no té cap exercici puntuat",
            [f"executa {pending} abans de crear cap examen"],
        )

    used = used_ids()
    blocked = set(exclude) | (set() if allow_repeats else set(used))
    available = [e for e in everything if e.id not in blocked and readable(e)]
    if not available and any(e.id not in blocked for e in everything):
        raise _no_corpus()
    slots = slots_of(subject, rng)
    same_block = config.EXAM_PLAN[subject]["options"]["same_block"]

    # Les combinacions possibles només depenen del que hi ha disponible, que no
    # canvia: es calculen un cop i no a cada intent.
    by_slot = {
        slot.index: candidates(slot, available, same_block, rng) for slot in slots
    }

    for slot in slots:
        if by_slot[slot.index]:
            continue
        names = ", ".join(config.BLOCKS[subject][b] for b in slot.blocks)
        recycl = [e for e in everything if e.block in slot.blocks and e.id in used]
        raise Shortfall(
            f"l'exercici {slot.number} ({names}) no té cap combinació "
            f"disponible que no hagi sortit ja",
            [
                f"reutilitzar un dels {len(recycl)} exercicis d'aquests blocs que "
                f"ja han sortit (`--allow-repeats`)",
                "ampliar el corpus amb més anys (`/pau-init`) i tornar a rankejar",
            ],
        )

    low = sum(min(p.difficulty for p in by_slot[s.index]) for s in slots) / len(slots)
    high = sum(max(p.difficulty for p in by_slot[s.index]) for s in slots) / len(slots)
    if not low - tolerance <= level <= high + tolerance:
        raise Shortfall(
            f"amb els exercicis que queden, el nivell mitjà només pot anar de "
            f"{low:.1f} a {high:.1f}, i n'has demanat {level:.1f}",
            [
                f"demanar un nivell dins del marge (per exemple {max(low, min(high, level)):.1f})",
                "eixamplar el marge amb `--tolerance`",
                "permetre repeticions amb `--allow-repeats`",
            ],
        )

    best: tuple[dict[int, Pick], float] | None = None
    for attempt in range(ATTEMPTS):
        try:
            result, mean = _build(slots, by_slot, level,
                                  random.Random(seed * 1000 + attempt))
        except Shortfall:
            continue
        if best is None or abs(mean - level) < abs(best[1] - level):
            best = (result, mean)
        if abs(mean - level) <= 0.15:
            break

    if best is None:
        raise Shortfall("no s'ha pogut muntar cap examen amb aquests requisits",
                        ["prova `--allow-repeats` o un nivell diferent"])

    result, mean = best
    if abs(mean - level) > tolerance:
        raise Shortfall(
            f"el més a prop del nivell {level:.1f} que s'ha pogut arribar és "
            f"{mean:.2f}, fora del marge de ±{tolerance:.2f}",
            [
                f"acceptar el nivell {mean:.2f}",
                "eixamplar el marge amb `--tolerance`",
                "permetre repeticions amb `--allow-repeats`",
            ],
        )

    for slot in slots:
        slot.picked = result[slot.index]

    summary = {
        "subject": subject,
        "subject_name": config.subject_of(subject),
        "requested_level": level,
        "level": round(mean, 2),
        "seed": seed,
        "allow_repeats": allow_repeats,
        "structure": config.EXAM_PLAN[subject]["description"],
    }
    return slots, summary


# --- Recanvi d'un exercici concret -----------------------------------------


def replace(tex: Path, number: int, which: str | None, wanted: str | None,
            level: float | None) -> dict:
    """Proposa el recanvi d'un exercici, o d'una de les seves parts.

    Respecta la posició que ocupa dins de l'estructura oficial i no repeteix
    res del que ja ha sortit.
    """
    from . import check  # import local: `check` ja importa aquest mòdul

    if not tex.exists():
        raise Shortfall(f"no existeix {tex}", [])
    text = tex.read_text(encoding="utf-8")
    subject = check.subject_of(text)
    if subject not in config.SUBJECTS:
        raise Shortfall(f"{tex.name} no diu de quina assignatura és", [])

    questions = check.questions_of(text)
    if not 1 <= number <= len(questions):
        raise Shortfall(
            f"{tex.name} té {len(questions)} exercicis i n'has demanat el {number}", []
        )
    question = questions[number - 1]
    slot = slots_of(subject)[number - 1]
    # Quins exercicis porten opcions es tria a l'atzar, i aquest examen ja ho
    # va decidir: mana la seva estructura real, no la teòrica.
    slot.with_options = question["with_options"]

    current = question["ids"]
    if len(current) > 1 and which is None:
        raise Shortfall(
            f"l'exercici {number} de {tex.name} té {len(current)} parts "
            f"({', '.join(current)}); digues quina vols canviar",
            [f"--which {label}" for label in ("A", "B")[:len(current)]],
        )
    #: `A`/`B` per a les opcions, `1`/`2` per als components d'un exercici
    #: compost. Un valor desconegut no pot caure a la primera part en silenci:
    #: qui escrigui `--which C` acabaria canviant l'opció A sense saber-ho.
    positions = {"A": 0, "B": 1, "1": 0, "2": 1}
    if which is None:
        position = 0
    elif which.upper() in positions:
        position = positions[which.upper()]
    else:
        raise Shortfall(
            f"«{which}» no diu quina part de l'exercici {number} vols canviar",
            ["--which A o --which B si té dues opcions",
             "--which 1 o --which 2 si és compost"],
        )
    if position >= len(current):
        raise Shortfall(
            f"l'exercici {number} no té la part «{which}»: només en té "
            f"{config.plural(len(current), 'part')}", [])
    outgoing = current[position]

    component = slot.components[min(position, len(slot.components) - 1)] \
        if slot.kind == "compost" else slot.components[0]

    by_id = {e.id: e for e in pool(subject)}
    if outgoing not in by_id:
        raise Shortfall(f"«{outgoing}» no és al catàleg", [])

    used = used_ids()
    keep = {i for i in current if i != outgoing}
    blocked = set(used) | keep

    if wanted:
        candidate = by_id.get(wanted)
        if candidate is None:
            raise Shortfall(f"«{wanted}» no és al catàleg o no està puntuat", [])
        if not readable(candidate):
            raise _no_corpus()
        problems = []
        if candidate.block not in component.blocks:
            names = ", ".join(config.BLOCKS[subject][b] for b in component.blocks)
            problems.append(
                f"és {_de(config.BLOCKS[subject][candidate.block])} i en aquesta "
                f"posició hi va {names}"
            )
        if wanted in used:
            problems.append(f"ja surt a {', '.join(sorted(set(used[wanted])))}")
        if slot.with_options and keep:
            other = by_id[next(iter(keep))]
            if config.EXAM_PLAN[subject]["options"]["same_block"] \
                    and other.block != candidate.block:
                problems.append(
                    f"les dues opcions han de ser del mateix bloc i l'altra és de "
                    f"{config.BLOCKS[subject][other.block]}"
                )
        if problems:
            raise Shortfall(
                f"«{wanted}» no pot ocupar aquesta posició: {'; '.join(problems)}",
                ["tria'n un altre, o deixa que el busqui `select` sense `--with`"],
            )
        chosen = [candidate]
    else:
        target = level if level is not None else by_id[outgoing].difficulty
        blocks = set(component.blocks)
        if slot.with_options and keep and \
                config.EXAM_PLAN[subject]["options"]["same_block"]:
            blocks = {by_id[next(iter(keep))].block}
        fitting = [e for e in by_id.values()
                   if e.block in blocks and e.id not in blocked]
        chosen = sorted(
            (e for e in fitting if readable(e)),
            key=lambda e: (abs(e.difficulty - target), e.id),
        )[:5]
        if fitting and not chosen:
            raise _no_corpus()
        if not chosen:
            raise Shortfall(
                "no queda cap exercici d'aquests blocs que no hagi sortit ja",
                ["indicar-ne un concret amb `--with`, encara que es repeteixi",
                 "ampliar el corpus amb més anys (`/pau-init`)"],
            )

    return {
        "exam": str(tex),
        "subject": subject,
        "subject_name": config.subject_of(subject),
        "question": number,
        "kind": slot.kind,
        "which": which,
        "points": component.points,
        "role": component.role,
        "outgoing": by_id[outgoing].as_dict(),
        "keep": [by_id[i].as_dict() for i in sorted(keep) if i in by_id],
        "proposals": [e.as_dict() for e in chosen],
    }


# --- Sortida ---------------------------------------------------------------


def as_json(slots: list[Slot], summary: dict) -> str:
    payload = dict(summary)
    payload["questions"] = [
        {
            "number": slot.number,
            "kind": slot.picked.kind,
            "block": slot.picked.exercises[0].block,
            "block_name": config.BLOCKS[summary["subject"]][slot.picked.exercises[0].block],
            "with_options": slot.with_options,
            "points": config.POINTS_PER_QUESTION,
            "difficulty": round(slot.picked.difficulty, 2),
            "exercises": [
                dict(exercise.as_dict(), points_here=component.points, role=component.role)
                for exercise, component in zip(slot.picked.exercises, slot.picked.components)
            ],
        }
        for slot in slots
    ]
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _describe(exercise: Exercise, indent: str) -> None:
    print(f"{indent}{exercise.source} p. "
          f"{','.join(map(str, exercise.statement_pages))}"
          f"  |  {exercise.solutions_source} p. "
          f"{','.join(map(str, exercise.solution_pages))}")
    if exercise.figures:
        print(f"{indent}figures: {', '.join(exercise.figures)}")


def report(slots: list[Slot], summary: dict) -> None:
    print(f"{summary['subject_name']} — nivell demanat {summary['requested_level']:.1f}, "
          f"nivell de la tria {summary['level']:.2f} (llavor {summary['seed']})")
    if summary["allow_repeats"]:
        print("Amb repeticions permeses: hi pot haver exercicis ja utilitzats.")
    print()
    for slot in slots:
        pick = slot.picked
        block = config.BLOCKS[summary["subject"]][pick.exercises[0].block]
        head = f"Exercici {slot.number}. {block}"
        if pick.kind == "opcions":
            head += "  (dues opcions)"
        elif pick.kind == "compost":
            head += "  (compost)"
        print(head)
        for i, (exercise, component) in enumerate(zip(pick.exercises, pick.components)):
            if pick.kind == "opcions":
                prefix = f"  Opció {'AB'[i]}: "
            elif pick.kind == "compost":
                name = config.BLOCKS[summary["subject"]][exercise.block]
                prefix = f"  {component.points:g} p {_de(name)}: "
            else:
                prefix = "  "
            print(f"{prefix}{exercise.label()}")
            _describe(exercise, " " * len(prefix))
        print()


def report_replace(plan: dict) -> None:
    print(f"{plan['subject_name']} — {plan['exam']}, exercici {plan['question']}"
          f" ({plan['kind']})")
    outgoing = plan["outgoing"]
    print(f"\nSurt:  {outgoing['id']} [dif. {outgoing['difficulty']}] {outgoing['title']}")
    for keep in plan["keep"]:
        print(f"Es queda: {keep['id']} [dif. {keep['difficulty']}] {keep['title']}")
    print(f"\nRecanvis possibles per al fragment de {_punts(plan['points'])} "
          f"({plan['role']}), del més a prop de la dificultat actual al menys:")
    for exercise in plan["proposals"]:
        print(f"  {exercise['id']:<28} [dif. {exercise['difficulty']}] "
              f"{exercise['block_name']} — {exercise['title']}")
        print(f"  {'':<28} {exercise['source']} p. "
              f"{','.join(map(str, exercise['statement_pages']))}"
              f"  |  {exercise['solutions_source']} p. "
              f"{','.join(map(str, exercise['solution_pages']))}")


def report_used() -> None:
    used = used_ids()
    if not used:
        print("Cap exercici utilitzat encara.")
        return
    for identifier in sorted(used):
        print(f"  {identifier:<28} {', '.join(sorted(set(used[identifier])))}")
    print(f"\n{config.plural(len(used), 'exercici', 'exercicis')} ja utilitzats "
          f"en {config.plural(len(exam_files()), 'examen', 'exàmens')}.")


# --- Línia d'ordres --------------------------------------------------------


def add_arguments(parser) -> None:
    parser.add_argument(
        "-s", "--subject", choices=sorted(config.SUBJECTS), help="assignatura de l'examen"
    )
    parser.add_argument(
        "--level", type=float, help="nivell mitjà de dificultat desitjat, d'1 a 10"
    )
    parser.add_argument(
        "--tolerance", type=float, default=DEFAULT_TOLERANCE,
        help=f"marge acceptat sobre el nivell (per defecte {DEFAULT_TOLERANCE})",
    )
    parser.add_argument(
        "--seed", type=int, default=1,
        help="llavor: la mateixa llavor dona la mateixa tria; canvia-la per veure'n una altra",
    )
    parser.add_argument(
        "--allow-repeats", action="store_true",
        help="permet exercicis que ja han sortit en exàmens anteriors",
    )
    parser.add_argument(
        "--exclude", action="append", default=[], metavar="ID",
        help="descarta un exercici concret (repetible)",
    )
    parser.add_argument("--json", action="store_true", help="sortida en JSON, per a un agent")
    parser.add_argument(
        "--used", action="store_true", help="llista els exercicis ja utilitzats i on"
    )
    parser.add_argument(
        "--replace", type=Path, metavar="EXAMEN.TEX",
        help="proposa el recanvi d'un exercici d'un examen ja fet",
    )
    parser.add_argument(
        "--question", type=int, help="número de l'exercici a canviar, amb --replace"
    )
    parser.add_argument(
        "--which", help="quina part de l'exercici: `A`/`B` si té opcions, `1`/`2` si és compost"
    )
    parser.add_argument(
        "--with", dest="wanted", metavar="ID",
        help="exercici concret que hi vols posar; sense això, es busca l'equivalent",
    )


def _fail(shortfall: Shortfall) -> int:
    print(f"No es pot complir el que s'ha demanat: {shortfall.reason}", file=sys.stderr)
    if shortfall.options:
        print("\nSortides possibles:", file=sys.stderr)
        for option in shortfall.options:
            print(f"  - {option}", file=sys.stderr)
    print("\n`select` no rebaixa els requisits pel seu compte: cal decidir-ho.",
          file=sys.stderr)
    return 3


def run(args) -> int:
    if args.used:
        report_used()
        return 0

    if args.replace:
        if args.question is None:
            print("Amb --replace cal indicar --question.", file=sys.stderr)
            return 2
        try:
            plan = replace(args.replace, args.question, args.which, args.wanted, args.level)
        except Shortfall as shortfall:
            return _fail(shortfall)
        if args.json:
            print(json.dumps(plan, ensure_ascii=False, indent=2))
        else:
            report_replace(plan)
        return 0

    if not args.subject or args.level is None:
        print("Cal indicar -s/--subject i --level (o bé --used o --replace).", file=sys.stderr)
        return 2
    if not 1 <= args.level <= 10:
        print("El nivell ha de ser entre 1 i 10.", file=sys.stderr)
        return 2

    try:
        slots, summary = build_exam(
            args.subject, args.level,
            tolerance=args.tolerance, seed=args.seed,
            allow_repeats=args.allow_repeats, exclude=set(args.exclude),
        )
    except Shortfall as shortfall:
        return _fail(shortfall)

    if args.json:
        print(as_json(slots, summary))
    else:
        report(slots, summary)
    return 0
