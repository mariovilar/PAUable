# El corpus i el catàleg

## Nomenclatura dels PDF

Els fitxers conserven el nom d'origen:

```
data/pdfs/<assig>/<any>/pau_<assig><aa><conv><tipus>[_tei].pdf
```

| Tros | Valors |
|---|---|
| assignatura | `fisi` (Física), `mate` (Matemàtiques) |
| any | dos dígits |
| convocatòria | `j` (juny), `s` (setembre) |
| tipus | `l` (enunciat), `p` (correcció) |
| variant | `_tei` per a una sèrie addicional, alguns anys |

`data/pdfs/mate/2021/pau_mate21jl.pdf` és l'enunciat de matemàtiques del juny
del 2021. **Cada enunciat té la seva correcció al mateix directori**: canvia la
`l` per una `p`.

La carpeta ja codifica assignatura i any; el nom es manté igual que a l'origen
perquè les reexecucions hi puguin mapar sense ambigüitat.

## L'estructura de la prova canvia amb el temps

| Assignatura | Anys | Què diu la portada |
|---|---|---|
| Física | 2021–2022 | «Responeu a QUATRE dels vuit problemes» |
| Física | 2023–2024 | «Responeu a QUATRE dels set problemes» |
| Matemàtiques | 2021–2024 | «Responeu a QUATRE de les sis qüestions» |
| Totes dues | 2025– | «Consta de QUATRE exercicis obligatoris» |

Ja són quatre estructures en cinc anys, i **no són les úniques que hi ha
hagut**: les PAU existeixen des de molt abans i cada reforma curricular n'ha
canviat alguna cosa. El projecte no en manté cap taxonomia, perquè no la podria
completar amb el que sap: qui catalogui un PDF **llegeix la portada** i no
dedueix res de l'any. Que física passés de vuit problemes a set entre el 2022 i
el 2023 és el recordatori que costa menys mirar-ho que endevinar-ho.

Els exercicis dels anys anteriors es reutilitzen igualment, però **l'estructura
dels exàmens que genera el projecte és sempre la vigent**, la que hi ha a
`data/info/`. I compte amb el corpus antic: un exercici d'un currículum
anterior pot avaluar coses que avui no entren, i llavors no s'ha de catalogar.

**Un PDF pot contenir més d'un examen.** Les convocatòries de juny del format
antic porten dues sèries en un sol fitxer de 32 pàgines. La sèrie es llegeix de
la portada, sempre; `catalog --check-sources` ho verifica.

## L'estructura oficial de la prova

És a `data/info/<assig>/estructura_*.pdf` i està codificada a `EXAM_PLAN`, a
`scripts/pau/config.py`, que és el que llegeix `select`.

La transcripció és a mà i a posta. Quan el document oficial canvia, `doctor` ho
detecta —`config.py` porta l'empremta del material amb què es va revisar— i
demana `/pau-check estructura`, que contrasta les dues coses i informa. Vegeu
[00-inici-rapid.md](00-inici-rapid.md#quan-canvia-la-normativa).

**Física.** Quatre exercicis de 2,5 punts, un per bloc de sabers i en l'ordre
dels blocs, amb dos apartats d'1,25. **Dos dels quatre ofereixen dues opcions
(A o B), i les dues opcions són sempre del mateix bloc que l'exercici.** Quins
dos exercicis les ofereixen no està predefinit: varia entre sèries. Calen, per
tant, sis exercicis.

**Matemàtiques.** Quatre exercicis de 2,5 punts: un d'Anàlisi, un d'Àlgebra i
geometria, un tercer que combina Probabilitat (1,5 punts) amb un altre bloc del
temari (1 punt), i un quart amb dues opcions que poden ser de qualsevol part del
temari. Calen cinc exercicis.

El tercer exercici de matemàtiques no és de probabilitat pura, i per això
`EXAM_PLAN` el declara **compost**: una llista de components, cadascun amb els
seus blocs i els seus punts. `select` hi tria un exercici per component —els
apartats de probabilitat d'un i un apartat d'1 punt d'un altre— i prefereix,
per al fragment, exercicis que a l'original ja tinguessin un apartat d'aquell
valor, perquè costi a l'alumne el temps que li ha de costar.

Als exàmens del 2025 endavant l'original ja ve compost: un sol exercici de
`probabilitat` amb un apartat final d'anàlisi o d'àlgebra. Aquests es poden fer
servir sencers, i llavors l'exercici en porta una sola procedència. `check`
accepta les dues formes.

## El catàleg

Un fitxer JSON per PDF d'enunciat:

```
data/catalog/<assignatura>/<nom-del-pdf>.json
```

És el registre escrit que fa que la classificació del corpus no s'hagi de
repetir. **És el que val la pena conservar**: els PDF es tornen a baixar en un
minut, però el catàleg costa una passada sencera de lectura per tot el corpus.
No és al repositori; la còpia de la teva màquina és l'única que hi ha.

```json
{
  "source": "data/pdfs/fisi/2025/pau_fisi25jl.pdf",
  "solutions_source": "data/pdfs/fisi/2025/pau_fisi25jp.pdf",
  "subject": "fisi",
  "year": 2025,
  "convocation": "j",
  "series": 1,
  "variant": "",
  "format": "quatre-obligatoris",
  "exercises": [
    {
      "id": "fisi-2025-j-s1-e1",
      "number": 1,
      "option": null,
      "block": "camp-gravitatori",
      "topics": ["orbites-circulars", "energia-mecanica"],
      "title": "Brossa espacial a l'Estació Espacial Internacional",
      "summary": "Deduir la velocitat orbital i calcular l'energia mecànica de l'EEI.",
      "statement_pages": [2],
      "solution_pages": [2, 3],
      "figures": [],
      "points": 2.5,
      "parts": [{"label": "a", "points": 1.25}, {"label": "b", "points": 1.25}],
      "difficulty": 5,
      "difficulty_rationale": "Dos apartats independents..."
    }
  ]
}
```

| Camp | Nota |
|---|---|
| `id` | `<assig>-<any>-<conv>-s<sèrie>-e<número>[-a\|-b]`, en minúscules. És la clau de tot: d'aquí en surt la procedència que s'imprimeix a l'examen. |
| `format` | El que diu la portada, en una etiqueta: `"quatre-de-vuit"`, `"quatre-de-set"`, `"quatre-de-sis"`, `"quatre-obligatoris"`. **Vocabulari obert i cap ordre no hi branca**: és per orientar-se, i una estructura nova hi porta una etiqueta nova sense tocar codi. |
| `series` | **De la portada del PDF**, que sempre diu «Sèrie N». Mai deduïda. |
| `option` | `"A"`, `"B"` o `null`. Cada opció és un exercici independent. |
| `statement_pages`, `solution_pages` | Pàgines **del PDF**, no els números impresos al peu. |
| `figures` | Rutes relatives a `data/figures/`. |
| `difficulty` | 1–10, **relativa al seu bloc**. L'escriu només `catalog --set-difficulty`. |

## Els blocs de sabers

Física: `camp-gravitatori`, `camp-electromagnetic`, `vibracions-ones`,
`moderna`.

Matemàtiques: `analisi`, `algebra-geometria`, `probabilitat`.

Surten de `BLOCKS` a `config.py`, amb el nom oficial que s'imprimeix a cada
exercici de l'examen. Qualsevol altre codi fa fallar la validació. El temari
detallat de cada bloc és a `data/temari/`.

**Canviar `BLOCKS` invalida el catàleg sencer**: cada exercici hi està
classificat pel codi de bloc, de manera que reanomenar-ne un o partir-ne un en
dos vol dir migrar tots els JSON o tornar a fer `/pau-rank`. Per això no es
toca sol quan canvia la normativa, i per això `/pau-check estructura` informa
en comptes d'arreglar.

## El sostre del corpus

`catalog --status` acaba dient quants exàmens més es poden fer sense repetir cap
exercici, i quin bloc ho limita. No és una curiositat: **la probabilitat no va
entrar al temari de matemàtiques fins al 2024**, de manera que els exàmens de
2021–2023 no en tenen cap. Amb tot el corpus disponible hi ha vuit exercicis de
probabilitat, i cada examen de matemàtiques en gasta un.

## La dificultat

Un 7 vol dir «més difícil que el 70% dels exercicis **d'aquest mateix bloc**,
mirant tots els anys». No es comparen blocs entre ells: cadascun fa servir tota
l'escala. Cada puntuació porta el seu raonament escrit al costat.

El barem oficial de punts **no** és un indicador de dificultat: tots els
exercicis valen 2,5 punts.

## Validació

```bash
python3 scripts/exams.py catalog --validate       # esquema, blocs, ids, rang
python3 scripts/exams.py catalog --check-sources  # contrasta amb els PDF
```

`--validate` comprova els camps obligatoris, que el codi de bloc existeixi, que
no hi hagi identificadors repetits i que la dificultat sigui un enter d'1 a 10.
Retorna codi 1 si hi ha problemes, de manera que es pot encadenar.

`--check-sources` va més enllà: obre els PDF, en llegeix les portades i comprova
que les sèries registrades hi siguin i que no se n'hagi deixat cap. Existeix
perquè aquest és l'error que més estona ha fet perdre: donar per suposat que un
fitxer conté un sol examen quan en conté dos. També comprova que hi siguin les
figures que el catàleg referencia.
