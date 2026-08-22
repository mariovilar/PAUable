# La suite de Python

Tot el que el projecte pot fer sense criteri. **Cap dependència externa**:
només biblioteca estàndard, així que no cal entorn virtual ni `pip install`.

Un únic punt d'entrada, sempre des de l'arrel del projecte:

```bash
python3 scripts/exams.py --help
python3 scripts/exams.py <ordre> [opcions]
```

Les ordres surten a `--help` en l'ordre en què s'utilitzen.

---

## `doctor`

Diu si l'entorn està a punt i quin és el pas següent. És l'ordre a executar
quan no saps per on vas.

```bash
python3 scripts/exams.py doctor
```

Comprova les eines externes (poppler, latexmk, els paquets de LaTeX que la
classe necessita) i l'estat del material: documentació oficial, temaris, corpus,
catàleg i exàmens generats. Acaba dient `/pau-init`, `/pau-rank` o `/pau-create`
segons què falti. Codi de sortida 1 si falta una eina imprescindible.

També avisa quan **el material oficial de `data/info/` ha canviat** i el
projecte encara no s'hi ha adaptat: temari fet d'una versió anterior, o blocs i
estructura de `config.py` sense revisar.

---

## `download`

Descarrega enunciats i correccions des de [selecat.cat](https://selecat.cat/pau)
i els organitza a `data/pdfs/<assignatura>/<any>/`.

```bash
python3 scripts/exams.py download                       # tot
python3 scripts/exams.py download -s fisi -c j          # física, juny
python3 scripts/exams.py download --from-year 2023 --to-year 2024 --tei
python3 scripts/exams.py download -n                    # simulació
```

| Opció | Per defecte | Què fa |
|---|---|---|
| `-s`, `--subject` | totes | Assignatura (`fisi`, `mate`). Repetible. |
| `-c`, `--convocation` | totes dues | `j` (juny) o `s` (setembre). Repetible. |
| `--from-year` | `2021` | Primer any. |
| `--to-year` | l'any en curs | Darrer any. |
| `--tei` | desactivat | Inclou la sèrie `_tei`. |
| `-f`, `--force` | desactivat | Torna a baixar el que ja hi és. |
| `-n`, `--dry-run` | desactivat | Diu què faria sense tocar el disc. |
| `-j`, `--jobs` | `4` | Descàrregues simultànies. |
| `--timeout` | `30` | Segons màxims per petició. |

Com es comporta:

- **Idempotent.** Si el fitxer ja hi és, no el torna a baixar.
- **Escriptura atòmica.** Escriu a un `.part` i el reanomena en acabar, així una
  interrupció no deixa mai un PDF truncat que després es doni per bo.
- **Validació.** Comprova el codi HTTP i que el contingut comenci per `%PDF`.
- **Reintents.** Tres intents amb espera creixent en errors de xarxa i en
  respostes 429 i 5xx. Els 404 no es reintenten.
- **Un 404 no és un error.** Es reporta com a *no disponible*: aquella
  combinació no existeix a l'origen.

Codi de sortida: `0` si tot bé, `1` si algun fitxer ha fallat, `2` si els
arguments no tenen sentit.

---

## `temari`

**No escriu el temari**: el vigila. Qui l'escriu és l'agent `pau-temari`,
llegint el currículum i l'estructura de la prova de `data/info/`; aquesta ordre
és la que se n'adona quan aquell material ha canviat i el temari s'ha quedat
enrere.

```bash
python3 scripts/exams.py temari                    # estat de les dues assignatures
python3 scripts/exams.py temari --stamp -s fisi    # després de refer-lo
python3 scripts/exams.py temari --empremtes        # per actualitzar REVISED_INFO
```

| Opció | Què fa |
|---|---|
| `-s`, `--subject` | Assignatura (repetible). Per defecte, totes dues. |
| `--stamp` | Segella el temari amb l'empremta del material actual. |
| `--empremtes` | Imprimeix les empremtes de `data/info/`, a punt per copiar. |

Sense opcions diu, per assignatura, `al dia`, `obsolet` o `absent`, i surt amb
codi 1 si n'hi ha cap que no estigui al dia.

### Com ho sap

Calcula un resum (SHA-256, escurçat) del contingut de tots els PDF de
`data/info/<assig>/`, i el compara amb el que el fitxer generat porta escrit a
la capçalera:

```latex
%% Empremta de data/info/fis: 9ae70b500a2e (7 PDF). Si canvia, el temari s'ha de refer.
```

Aquesta línia la posa `--stamp`, que és l'últim pas de l'agent que escriu el
temari. Un temari **sense** segell compta com a obsolet: no es pot saber d'on
va sortir, i donar-lo per bo és exactament el que faria que un canvi de
normativa passés desapercebut.

### I l'estructura de la prova

`BLOCKS`, `EXAM_PLAN` i els punts de `config.py` surten dels mateixos documents
que el temari, però **no es poden regenerar**: són el que llegeixen `select` i
`check`, i canviar-los és decidir què és un examen vàlid. `config.py` porta
`REVISED_INFO`, l'empremta del material amb què es van revisar per últim cop.

Quan deixa de quadrar, aquesta ordre —i `doctor`— demanen
`/pau-check estructura`, que contrasta el codi amb la normativa i informa. Un
cop revisat, es posa `REVISED_INFO` al dia amb `--empremtes`. Fer-ho **abans**
d'haver revisat res buida el mecanisme de sentit.

---

## `pdf`

Extreu material dels PDF. És l'eina de lectura dels agents.

```bash
python3 scripts/exams.py pdf <fitxer.pdf> --pages 2-5 --render
python3 scripts/exams.py pdf <fitxer.pdf> --pages 6 --figures --out data/figures/fisi/2025
python3 scripts/exams.py pdf <fitxer.pdf> --pages 2-5 --text
```

| Opció | Què fa |
|---|---|
| `--render` | Renderitza les pàgines a PNG dins de `build/pages/<nom>/`. |
| `--figures` | Extreu les imatges incrustades a `--out`. |
| `--text` | Bolca el text amb `pdftotext -layout`. |
| `-p`, `--pages` | `3`, `2-5`, `2,4,6` o `2-4,8`. Per defecte, totes. |
| `--dpi` | Resolució de `--render`, per defecte 150. |

**`--text` no és fiable per al contingut.** A matemàtiques les fórmules són
imatges incrustades i el text pla les perd sense avisar: on l'enunciat diu
«Considereu la funció *f(x)* = (x²−2x)/(x−1)», `pdftotext` n'extreu «Considereu
la funció .». Serveix per orientar-se sobre quines pàgines mirar; per llegir de
debò, `--render`.

`--pages` accepta llistes no contigües a posta: els exercicis d'un examen estan
escampats i demanar-les totes en una crida estalvia molt de temps.

Requereix poppler.

---

## `catalog`

Consulta i valida el catàleg. **L'única escriptura que fa és
`--set-difficulty`**, que és un camí estret i bloquejat.

```bash
python3 scripts/exams.py catalog --status         # cobertura per bloc
python3 scripts/exams.py catalog --pending        # què falta
python3 scripts/exams.py catalog --validate       # esquema, blocs, ids, rang
python3 scripts/exams.py catalog --check-sources  # contrasta amb els PDF
python3 scripts/exams.py catalog --stats          # distribució de dificultat
python3 scripts/exams.py catalog --topics         # vocabulari i duplicats
python3 scripts/exams.py catalog --list -s fisi --block camp-gravitatori --max-difficulty 6
```

`--check-sources` contrasta el catàleg amb el disc: que els PDF d'origen hi
siguin, que les sèries que diu siguin les de les portades, que no s'hagi deixat
cap sèrie sense catalogar —un mateix PDF pot contenir dos exàmens— i que **les
figures que referencia existeixin**. Aquest últim és el que detecta l'estat
enganyós: un catàleg complet sense les seves figures sembla que no falti res i
després els exàmens no compilen.

`--pending` diu què queda per catalogar i, **agrupats per bloc**, quins
exercicis no tenen dificultat. L'agrupació és per bloc i no per fitxer perquè
és així com es reparteix la feina de puntuar: en ampliar el corpus, diu
exactament quants agents cal llançar.

`--stats` dibuixa la distribució de dificultat per bloc. Serveix per detectar la
patologia típica: un bloc on tot cau entre 5 i 7 no s'ha puntuat.

`--topics` marca parells d'etiquetes prou semblants per ser la mateixa cosa
(`velocitat-escapament` i `velocitat-descapament`). Marca *sospitosos*, no
fusiona: `desintegracio-alfa` i `desintegracio-beta` s'assemblen molt i són
coses diferents. El llindar s'ajusta amb `--similarity`.

`--set-difficulty <id> <1-10> --rationale "..."` escriu amb el fitxer bloquejat
(`flock`), i buida el buffer abans d'alliberar-lo. Sense això, dos agents que
puntuïn blocs diferents del mateix JSON es perden els canvis l'un de l'altre;
ha passat.

---

## `select`

Tria els exercicis d'un examen nou. Vegeu [01-flux.md](01-flux.md) per què això
és Python i no un agent.

```bash
python3 scripts/exams.py select -s fisi --level 6
python3 scripts/exams.py select -s mate --level 8 --json
python3 scripts/exams.py select --used
python3 scripts/exams.py select --replace exams/mate-01.tex --question 3 --which 2
```

| Opció | Què fa |
|---|---|
| `-s`, `--subject` | Assignatura. |
| `--level` | Nivell mitjà de dificultat desitjat, d'1 a 10. |
| `--tolerance` | Marge acceptat sobre el nivell (per defecte 0,75). |
| `--seed` | La mateixa llavor dona la mateixa tria; canvia-la per veure'n una altra. |
| `--allow-repeats` | Permet exercicis que ja han sortit. |
| `--exclude ID` | Descarta un exercici concret. Repetible. |
| `--json` | Sortida completa per a un agent. |
| `--used` | Llista els exercicis ja utilitzats i a quin examen. |
| `--replace` | Proposa el recanvi d'un exercici d'un examen ja fet. Vol `--question`. |
| `--question` | Número de l'exercici a canviar. |
| `--which` | Quina part: `A`/`B` si té opcions, `1`/`2` si és compost. |
| `--with` | Exercici concret que hi vols posar; sense això, el busca ell. |

Què fa exactament:

1. Carrega tots els exercicis **puntuats** de l'assignatura.
2. En treu els que ja surten en algun `.tex` de `exams/`. Els llegeix dels
   fitxers i no d'un registre a part, perquè un registre es pot desincronitzar i
   els fitxers no.
3. Aplica `EXAM_PLAN` de `config.py`: quants exercicis, de quin bloc cadascun, i
   quants ofereixen dues opcions. A física, quins dos exercicis porten opcions
   es tria a l'atzar, com als originals.
4. Reparteix el nivell demanat entre els exercicis amb un recorregut de ±1,5,
   de manera que la mitjana no es mou però l'examen té un exercici assequible i
   un d'exigent, com les proves reals.
5. Prova 400 construccions i es queda amb la que més s'acosta, penalitzant
   repetir el mateix examen d'origen, les parelles d'opcions desequilibrades i
   **els temes que un altre exercici de la prova ja cobreix**: una recta tangent
   al primer exercici i una altra al quart fan un examen que avalua menys del
   que sembla.

Amb `--replace` fa la mateixa feina per a un sol exercici: mira quina posició
ocupa dins de l'estructura, comprova que el recanvi hi encaixi de bloc, que no
hagi sortit en cap altre examen i —a física— que les dues opcions siguin del
mateix bloc. És el que fa possible `/pau-edit`.

**Codi de sortida 3: els requisits no es poden complir.** Imprimeix el motiu i
les sortides possibles. No és un error del programa; és una decisió que ha de
prendre l'usuari.

---

## `check`

Comprova un examen generat.

```bash
python3 scripts/exams.py check exams/fisi-01.tex
python3 scripts/exams.py check --all
python3 scripts/exams.py check exams/fisi-01.tex --no-compile
```

Comprova:

- que segueixi l'estructura oficial: nombre d'exercicis, blocs en la posició
  correcta, nombre d'exercicis amb opcions, i —a física— que les dues opcions
  siguin del mateix bloc;
- que cada exercici digui d'on surt i que l'identificador sigui al catàleg;
- que cap exercici es repeteixi, ni dins de l'examen ni contra els altres, i
  que dos exercicis diferents no comparteixin més d'un tema —un de sol pot ser
  un concepte transversal; dos ja és avaluar el mateix dues vegades;
- que les figures referenciades existeixin —les de l'enunciat i les del
  solucionari— i que no se n'hagi perdut cap que el catàleg registra;
- que no hi hagi cap `\\comanda` amb barra doble, que compila net i s'imprimeix
  com a text pla;
- que **cap número surti imprès amb punt decimal**: en català va coma, i es
  comprova sobre el PDF compilat, que és l'únic lloc on es veu;
- que el solucionari faci servir les comandes de la classe (`\solucio`,
  `\solucioapartat`, `\solucioopcio`) i no formes escrites a mà;
- que cada exercici resolt reparteixi els punts en la forma que li toca: a
  física, `\pauta` a cada pas; a matemàtiques, això i un `\pautacorreccio` per
  exercici (i un per cada opció);
- que compili, que **sumi 10 punts**, que cada exercici en valgui 2,5 i que
  cada opció els sumi pel seu compte —el total pot donar 10 amb els exercicis
  mal repartits— i que no hi hagi text fora del marge.

Els punts els llegeix de `build/<nom>.aux`, on els escriu la classe `exam`.
Comptar-los del `.tex` no serviria: la classe suma els punts de la pregunta i
els dels seus apartats, i aquest és precisament l'error que es busca.

---

## Afegir una ordre nova

1. Crea `scripts/pau/<ordre>.py` amb una docstring de mòdul (la primera línia
   surt a `--help`) i dues funcions:

   ```python
   def add_arguments(parser) -> None:
       """Declara les opcions de l'ordre."""

   def run(args) -> int:
       """Executa-la i retorna el codi de sortida."""
   ```

2. Registra-la a `COMMANDS`, a `scripts/exams.py`.

La resta del cablejat d'`argparse` és automàtic.

## Estructura

```
scripts/
  exams.py          punt d'entrada: construeix la CLI i despatxa les subordres
  pau/
    config.py       rutes, assignatures, blocs i estructura oficial de la prova
    doctor.py       l'ordre `doctor`
    download.py     l'ordre `download`
    temari.py       l'ordre `temari`: estat del temari i empremta de data/info/
    pdf.py          l'ordre `pdf`
    catalog.py      l'ordre `catalog`
    select.py       l'ordre `select`
    check.py        l'ordre `check`
```

`config.py` és l'única font de veritat de les rutes: moure `data/` de lloc és
canviar-hi una línia. `exams.py` s'executa com a fitxer, de manera que Python
posa `scripts/` al `sys.path` i `from pau import download` funciona sense
instal·lar res.
