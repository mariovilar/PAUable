"""Rutes del projecte, nomenclatura de les PAU i estructura oficial de la prova.

Font única de les rutes: si canvia on viuen les coses, es canvia aquí.

Els PDF de selecat.cat s'anomenen `pau_<assig><any><conv><tipus>.pdf`, per
exemple `pau_mate21jl.pdf` (matemàtiques, 2021, juny, enunciat).
"""

from __future__ import annotations

import datetime
from pathlib import Path

#: scripts/pau/config.py -> scripts/pau -> scripts -> arrel.
ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT / "data"

#: Documentació oficial de les PAU: estructura, criteris i currículum.
INFO_DIR = DATA_DIR / "info"

#: Corpus baixat: data/pdfs/<assignatura>/<any>/.
PDFS_DIR = DATA_DIR / "pdfs"

#: Figures extretes dels PDF: data/figures/<assignatura>/<any>/.
FIGURES_DIR = DATA_DIR / "figures"

#: Catàleg d'exercicis: data/catalog/<assignatura>/<font>.json.
CATALOG_DIR = DATA_DIR / "catalog"

#: Temari per assignatura. És al TEXINPUTS (vegeu latexmkrc), que és com
#: \temarioficial el troba.
TEMARI_DIR = DATA_DIR / "temari"

#: Exàmens generats, un fitxer .tex per examen.
EXAMS_DIR = ROOT / "exams"

#: Pàgines renderitzades i sortida de latexmk.
BUILD_DIR = ROOT / "build"

BASE_URL = "https://selecat.cat/pau"

#: Codi -> nom llegible. El codi és també el nom de la carpeta, el prefix dels
#: identificadors del catàleg i l'argument de \assignatura.
SUBJECTS = {
    "fisi": "Física",
    "mate": "Matemàtiques",
}

#: Subdirectori de data/info/ amb el material oficial de cada assignatura.
INFO_SUBDIRS = {
    "fisi": "fis",
    "mate": "mate",
}

CONVOCATIONS = {
    "j": "juny",
    "s": "setembre",
}

DOC_TYPES = {
    "l": "enunciat",
    "p": "correcció",
}

#: Primer any publicat a selecat.cat amb aquesta nomenclatura. Demanar-ne de
#: més antics no és cap error: surten com a «no disponible».
FIRST_YEAR = 2021

#: Els exàmens es publiquen durant l'estiu, així que el curs en marxa ja compta.
LAST_YEAR = datetime.date.today().year

#: Variants del mateix document. selecat.cat només publica la variant `_tei`
#: (una sèrie addicional) per a la convocatòria de juny de 2024 i 2025.
VARIANTS = {
    "": "",
    "_tei": "sèrie tei",
}

#: Blocs de sabers per assignatura, en l'ordre en què apareixen a l'examen.
#: Els codis són els que fa servir el catàleg; el text és el nom oficial i és
#: el que s'imprimeix a l'examen amb \blocexercici.
BLOCKS = {
    "fisi": {
        "camp-gravitatori": "Camp gravitatori",
        "camp-electromagnetic": "Camp electromagnètic",
        "vibracions-ones": "Vibracions i ones",
        "moderna": "Física relativista, quàntica, nuclear i de partícules",
    },
    "mate": {
        "analisi": "Anàlisi",
        "algebra-geometria": "Àlgebra i geometria",
        "probabilitat": "Probabilitat",
    },
}

#: Empremta de data/info/<assig>/ amb què es van revisar per últim cop BLOCKS,
#: EXAM_PLAN i els punts de la prova. Aquestes tres coses surten del material
#: oficial però no es poden regenerar soles: són el que llegeixen `select` i
#: `check`, i canviar-les és decidir què és un examen vàlid.
#:
#: `doctor` compara aquesta empremta amb la del disc. Si posen material nou a
#: data/info/ i el codi no s'ha mirat, avisa. Per posar-la al dia, un cop
#: revisat: `python3 scripts/exams.py temari --empremtes`.
REVISED_INFO = {
    "fisi": "9ae70b500a2e",
    "mate": "f1cf0ded96b6",
}

#: Estructura oficial de la prova, segons data/info/<assig>/estructura_*.pdf.
#: És el que llegeix `exams.py select` per muntar un examen nou, i és sempre la
#: vigent: els exercicis del corpus poden venir d'anys amb una altra estructura
#: —n'hi ha hagut quatre en cinc anys— però se'n reaprofiten els exercicis, no
#: la manera d'organitzar la prova. Vegeu data/info/README.md.
#:
#: `slots` és la llista d'exercicis, en ordre, amb els blocs que hi poden anar.
#: `options` diu quants ofereixen dues opcions A/B i si han de ser del mateix
#: bloc. Un `slot` amb `composite` es reparteix entre diversos components,
#: cadascun amb els seus blocs i els seus punts.
EXAM_PLAN = {
    "fisi": {
        "description": (
            "Quatre exercicis obligatoris de 2,5 punts, un per bloc de sabers i "
            "en l'ordre dels blocs, amb dos apartats de 1,25 punts cadascun. Dos "
            "dels quatre ofereixen dues opcions (A o B) del mateix bloc."
        ),
        "slots": [
            {"blocks": ["camp-gravitatori"]},
            {"blocks": ["camp-electromagnetic"]},
            {"blocks": ["vibracions-ones"]},
            {"blocks": ["moderna"]},
        ],
        #: `slots: None` vol dir que no està predefinit quins dos exercicis
        #: porten opcions: a l'original varia entre sèries.
        "options": {"count": 2, "slots": None, "same_block": True},
    },
    "mate": {
        "description": (
            "Quatre exercicis obligatoris de 2,5 punts: un d'Anàlisi, un "
            "d'Àlgebra i geometria, un tercer que combina Probabilitat (1,5 "
            "punts) amb un altre bloc del temari (1 punt), i un quart amb dues "
            "opcions (A o B) que poden ser de qualsevol part del temari."
        ),
        "slots": [
            {"blocks": ["analisi"]},
            {"blocks": ["algebra-geometria"]},
            # El tercer exercici oficial no és de probabilitat pura: 1,5 punts
            # de probabilitat i 1 d'un altre bloc, dins del mateix exercici.
            {"composite": [
                {"blocks": ["probabilitat"], "points": 1.5, "role": "principal"},
                {"blocks": ["analisi", "algebra-geometria"], "points": 1.0,
                 "role": "complementari"},
            ]},
            {"blocks": ["analisi", "algebra-geometria"]},
        ],
        "options": {"count": 1, "slots": [3], "same_block": False},
    },
}

#: Quatre exercicis de 2,5 punts. Un exercici no compost és un sol component
#: que val la pregunta sencera.
POINTS_PER_QUESTION = 2.5
TOTAL_POINTS = 10


def plural(count: int, singular: str, many: str | None = None) -> str:
    """«1 exercici», «3 exercicis»."""
    return f"{count} {singular if count == 1 else (many or singular + 's')}"


def subject_of(code: str) -> str:
    """Nom llegible d'una assignatura, per als missatges."""
    return SUBJECTS.get(code, code)


def info_dir(subject: str) -> Path:
    return INFO_DIR / INFO_SUBDIRS[subject]


def temari_path(subject: str) -> Path:
    return TEMARI_DIR / f"temari-{subject}.tex"
