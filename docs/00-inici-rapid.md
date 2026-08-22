# Inici ràpid

Aquest projecte genera exàmens de 2n de batxillerat a partir dels exàmens reals
de les PAU. El repositori porta el codi, la classe de LaTeX i la documentació
oficial de la prova; **el material de les PAU no hi és** i el porten les
comandes: primer el corpus, després el catàleg, després els exàmens.

## Abans de començar

Cal tenir instal·lat:

- **Python 3.9 o superior.** Cap dependència externa: només biblioteca
  estàndard, així que no hi ha `pip install` ni entorn virtual.
- **poppler** (`pdftotext`, `pdftoppm`, `pdfimages`, `pdfinfo`), per llegir els
  PDF. macOS: `brew install poppler`. Debian/Ubuntu: `apt install poppler-utils`.
- **TeX Live** amb `latexmk` i els paquets `exam`, `ebgaramond`, `newtxmath`,
  `siunitx` i `babel`. A macOS, MacTeX els porta tots.
- **Claude Code**, per a les fases que necessiten criteri.

Comprova-ho tot d'una tirada:

```bash
python3 scripts/exams.py doctor
```

`doctor` diu què falta i, si no falta res, quin és el pas següent. És l'ordre a
executar sempre que no sàpigues per on vas.

## Els tres passos

Des de Claude Code, a l'arrel del projecte:

### 1. `/pau-init`

Baixa els exàmens de les PAU dels anys i la convocatòria que li diguis, i
escriu el temari oficial de les dues assignatures llegint el currículum de
`data/info/`. Triga uns minuts i es pot repetir sense por: no torna a baixar el
que ja hi és, de manera que ampliar el corpus més endavant només costa els anys
nous.

**Torna-la a executar quan canviï la normativa.** Vegeu [Quan canvia la
normativa](#quan-canvia-la-normativa), aquí sota.

### 2. `/pau-rank`

Llegeix tot el corpus, classifica cada exercici per bloc de sabers i el puntua
d'1 a 10 de dificultat, deixant-ho escrit a `data/catalog/`.

**És la fase cara** —l'única que llegeix tots els PDF— i per això només es fa
un cop: el catàleg és un registre permanent. Amb un corpus de cinc anys són uns
200 exercicis i unes quantes desenes de minuts. Si amplies el corpus després,
només es classifica el que hi hagi de nou.

No esborris `data/catalog/` ni `data/figures/`: refer-los és tornar a pagar
aquesta fase sencera.

**Per ampliar el corpus més endavant** —una convocatòria nova— es repeteixen
`/pau-init` i `/pau-rank`, i totes dues es limiten al que falti: es baixa el que
no hi és, es classifica el que no està catalogat i es puntuen només els blocs
amb exercicis nous. La segona vegada costa una petita fracció de la primera.

### 3. `/pau-create`

Crea un examen complet, amb enunciats i solucions, de l'assignatura i el nivell
que triïs. No repeteix cap exercici que hagi sortit en exàmens anteriors. El
`.tex` va a `exams/` i el PDF a `build/`.

Repeteix-lo tantes vegades com exàmens vulguis.

### I després

```
/pau-edit exams/fisi-01.tex canvia l'exercici 2
```

Canvia un exercici d'un examen que ja existeix, i en refà l'enunciat i la
solució. Serveix tant per substituir-ne un com per arreglar-ne la solució o una
figura.

## I si vols revisar la feina

```
/pau-check rank      # el catàleg contra els PDF originals
/pau-check create    # un examen contra els seus enunciats i pautes
```

## On va cada cosa

| Directori | Al repositori | Què hi ha |
|---|:--:|---|
| `scripts/` | sí | La suite de Python: descàrrega, lectura de PDF, catàleg, selecció i comprovació. |
| `tex/` | sí | La classe `examen` i els seus paquets. |
| `docs/` | sí | Aquesta documentació. |
| `.claude/` | sí | Les comandes, els agents i la skill. |
| `data/info/` | sí | Documentació oficial de les PAU: estructura, criteris, currículum. |
| `data/pdfs/` | no | El corpus baixat. El porta `/pau-init`. |
| `data/temari/` | no | El temari de cada assignatura. El genera `/pau-init`. |
| `data/catalog/` | no | El catàleg d'exercicis. El genera `/pau-rank`. |
| `data/figures/` | no | Figures extretes dels PDF. Les generen `/pau-rank` i `/pau-create`. |
| `exams/` | no | Els exàmens generats. Hi queda el `latexmkrc`, que sí que hi és. |
| `build/` | no | Sortida de LaTeX i pàgines renderitzades. Regenerable sempre. |

Fora del repositori no vol dir prescindible. **El catàleg i les figures van
junts**: un catàleg sense les seves figures és un estat que sembla complet i no
compila, i les dues coses surten de la mateixa passada de `/pau-rank`. `doctor`
i `catalog --check-sources` ho detecten.

Del material de les PAU, l'únic que és al repositori és `data/info/`, que són
documents públics. Vegeu la [llicència](../README.md#llicència-i-material-de-les-pau).

## Quan canvia la normativa

Les PAU canvien de format i de temari de tant en tant. **La teva única feina és
tenir `data/info/` al dia**: hi poses els documents oficials nous —currículum,
estructura de la prova, criteris— i el projecte se n'adona sol.

Ara mateix està fet amb el **currículum del decret 171/2022** i el **model de
prova de les PAU 2025**, vigent al juny del 2026. Això és a
[`data/info/README.md`](../data/info/README.md), que és on ha de constar sempre
de què venim.

Com se n'adona: cada temari generat porta escrita una empremta del material que
el va originar, i `config.py` en porta una altra del material amb què es van
revisar els blocs i l'estructura. `doctor` les compara amb el que hi ha al disc.

| Què t'avisa | Què has de fer |
|---|---|
| «temari de X — fet d'una versió anterior de data/info/» | `/pau-init`, que el torna a escriure llegint els documents nous. |
| «estructura de X — data/info/ ha canviat des que es van revisar BLOCKS i EXAM_PLAN» | `/pau-check estructura`, que contrasta el codi amb la normativa i t'informa. |

El primer és automàtic. El segon no, i és a posta: `BLOCKS` i `EXAM_PLAN` són
el que llegeixen la tria d'exercicis i el comprovador, i canviar-los és decidir
què és un examen vàlid.

### Què arrossega un canvi de format

Perquè ningú se'n trobi cap de sorpresa, aquestes són totes les coses que un
canvi de normativa toca. `/pau-check estructura` les repassa:

| Si canvia | Arrossega |
|---|---|
| El temari | Res més. Es refà i ja està. |
| Els punts o el nombre d'exercicis | `EXAM_PLAN` i les constants de `config.py`. Els exàmens ja fets deixaran de passar `check`: no és error d'ells, és que la prova ha canviat. |
| Quins exercicis porten opcions, o el compost | `EXAM_PLAN`. |
| **Els blocs de sabers** | `BLOCKS`, i **el catàleg sencer queda invalidat**: cada exercici hi està classificat pel codi de bloc. Vol dir migrar els JSON o tornar a fer `/pau-rank`. |
| Que el tercer exercici de mates deixi de venir compost | `COMPOSITE_FROM` a `select.py`, que és l'únic lloc on el projecte afirma res sobre una estructura concreta. |
| Com donen els punts les pautes oficials | Les comprovacions de `check_solutions` a `check.py`, que avui esperen `\pauta` pas a pas a física i un `\pautacorreccio` final a matemàtiques. |

## Sense Claude Code

Tot el que és determinista funciona igual des del terminal —descàrrega, lectura
de PDF, consultes al catàleg, selecció d'exercicis i comprovació d'exàmens—:
vegeu [03-scripts.md](03-scripts.md). El que necessita criteri (classificar,
puntuar, redactar, resoldre) el fan els agents.
