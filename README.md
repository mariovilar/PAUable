# Exàmens de batxillerat a partir de les PAU

## Introducció

Genera exàmens de 2n de batxillerat de **Física** i **Matemàtiques** reutilitzant exercicis reals de les PAU de Catalunya. Baixa el corpus oficial, el classifica per bloc de sabers i el puntua per dificultat, i en munta exàmens nous -enunciat i solucionari- en LaTeX, seguint l'estructura oficial de la prova i sense repetir cap exercici que ja hagi sortit.

Cada exercici diu de quin examen surt, i cada solució reprodueix la pauta de correcció oficial amb el seu repartiment de punts.

### Motivació
Porto molts anys sent professor particular de Matemàtiques i de Física, i preparar simulacres de selectivitat any rere any és un procés repetitiu, lent i frustrant:
- _Estructures canviants:_ Els canvis constants de normativa i de models de prova obliguen a refer el format dels exàmens contínuament.
- _Feina duplicada:_ Buscar exercicis oficials, transcriure enunciats i copiar les pautes de correcció amb el desglossament de punts roba hores. Moltes.
- _Manca d'eines àgils:_ Sovint s'acaba reutilitzant material desfasat o improvisant combinacions d'exercicis sense un control real sobre la dificultat global del model.

Aquest projecte, doncs, neix per automatitzar tota la feina mecànica (descarregar, filtrar per blocs, maquetar en LaTeX i calcular el nivell) delegant a la IA només les tasques de criteri, per tal de disposar d'exàmens oficials llestos per imprimir en qüestió de minuts.

### Casos d'ús
1. **Professors de secundària**: Muntar simulacres d'examen fidels a l'estructura vigent per avaluar cada trimestre o preparar les PAU, amb enunciat i pauta de correcció oficial llestos per imprimir.
2. **Professors particulars**: Generar bateries de pràctica i exàmens a mida segons el nivell de l'alumne, sense repetir problemes ja treballats i disposant sempre de la solució oficial desglossada.
3. **Alumnes de batxillerat**: Autoavaluar-se amb exàmens inèdits que repliquen fidelment les condicions, el format i els criteris de puntuació reals de la selectivitat.


## Què cal

- **Python 3.9 o superior.** Cap dependència externa: només biblioteca
  estàndard, així que no hi ha `pip install` ni entorn virtual.
- **poppler** (`pdftotext`, `pdftoppm`, `pdfimages`, `pdfinfo`), per llegir els PDF. macOS: `brew install poppler`. Debian/Ubuntu: `apt install poppler-utils`.
- **TeX Live** amb `latexmk` i els paquets `exam`, `ebgaramond`, `newtxmath`, `siunitx` i `babel`. A macOS, MacTeX els porta tots.
- **[Claude Code](https://claude.com/claude-code)** per a les fases que
  necessiten criteri. La resta funciona des del terminal.

```bash
python3 scripts/exams.py doctor
```

`doctor` comprova tot això d'una tirada i diu quin és el pas següent.

## Posar-ho en marxa

El repositori porta el codi, la classe de LaTeX i la documentació oficial de la prova. El corpus, el catàleg i els exàmens es generen, i és el que fan aquestes comandes des de Claude Code:

```
/pau-init      baixa els exàmens de les PAU i genera el temari a partir de data/info/
/pau-rank      classifica i puntua tots els exercicis  ← la fase cara, un sol cop
/pau-create    munta un examen del nivell que demanis
/pau-edit      canvia un exercici d'un examen que ja existeix
/pau-check     revisa la feina feta, o el codi contra la normativa vigent
```

`/pau-rank` és l'única fase que llegeix el corpus sencer; deixa el resultat escrit a `data/catalog/` i no es repeteix. A partir d'aquí, cada `/pau-create` és barat (token-wise).

El `.tex` va a `exams/` i el PDF a `build/`.

## De quina normativa depèn

El projecte reprodueix l'estructura de prova i el temari que hi hagi a
[`data/info/`](data/info/): ara mateix, el **currículum del decret 171/2022** i el **model de prova de les PAU 2025**, que és el vigent al juny del 2026.

**Mantenir aquests documents al dia és feina de qui fa servir el projecte**, i és l'única feina de manteniment que hi ha. És a dir, que **queda al teu càrrec assegurar-te que els PDFs de /info representin l'estructura, la tipologia i els continguts actuals dels exàmens de l'assignatura que vulguis generar.**

Quan hi posis els PDF nous, `doctor` ho detecta i et diu què s'ha de refer: el temari el torna a escriure
`/pau-init`, i els blocs i l'estructura els revisa `/pau-check estructura` perquè decideixis tu. Vegeu
[data/info/README.md](data/info/README.md).

## Com està fet

```
   PDF de les PAU  ──▶  catàleg  ──▶  tria  ──▶  examen
   (data/pdfs/)         (JSON)       (select)   (exams/*.tex)

   /pau-init            /pau-rank    ────────  /pau-create  ────────
   baixar               llegir       triar     transcriure  resoldre
   determinista         criteri      det.      criteri      criteri
```

La frontera del mig és el que fa el projecte assequible d'executar. Tot el que és verificable -baixar, llegir PDF, mantenir el catàleg, **triar els exercicis** i comprovar els exàmens- és Python de biblioteca estàndard. Només el que demana criteri -classificar, puntuar la dificultat, transcriure enunciats i seguir les pautes- el fan agents, definits a `.claude/`.

Triar els exercicis sembla feina de criteri i no ho és: l'estructura oficial, el nivell mitjà i no repetir són restriccions. Les resol `exams.py select`.

## La documentació

Tota a [`docs/`](docs/), indexada a [`AGENTS.md`](AGENTS.md).

| Document | Què hi trobaràs |
|---|---|
| [00-inici-rapid.md](docs/00-inici-rapid.md) | Requisits, els tres passos i on va cada cosa. **Comença aquí.** |
| [01-flux.md](docs/01-flux.md) | Les quatre fases, qui fa què i per què. |
| [02-comandes.md](docs/02-comandes.md) | Les cinc comandes, una per una. |
| [03-scripts.md](docs/03-scripts.md) | La suite de Python, ordre per ordre. |
| [04-cataleg.md](docs/04-cataleg.md) | El corpus, l'estructura oficial de la prova i l'esquema del catàleg. |
| [05-latex.md](docs/05-latex.md) | La classe `examen` i els seus paquets. |
| [06-agents.md](docs/06-agents.md) | El repartiment d'agents i la política de models. |

## Sense Claude Code

Tot el que és determinista funciona igual des del terminal:

```bash
python3 scripts/exams.py --help
python3 scripts/exams.py download -s fisi -c j
python3 scripts/exams.py catalog --status
python3 scripts/exams.py select -s mate --level 6
python3 scripts/exams.py check exams/mate-01.tex
```

Vegeu [docs/03-scripts.md](docs/03-scripts.md). El que queda per fer a mà és classificar els exercicis, puntuar-ne la dificultat i escriure els `.tex`.

## Llicència i material de les PAU

El codi, la classe de LaTeX i la documentació d'aquest repositori són
[MIT](LICENSE).

**Els exàmens de les PAU no.** Són propietat de la Generalitat de Catalunya i aquest projecte no els redistribueix: `/pau-init` els baixa de [selecat.cat](https://selecat.cat/pau) a la màquina de qui l'executa, i tant el corpus com les figures que se'n treuen i els exàmens que se'n munten queden fora del repositori.

L'excepció és `data/info/`, que conté els documents públics d'estructura de la prova, criteris d'avaluació i currículum, inclosos aquí perquè el projecte se'n serveix per generar el temari. Són igualment de la Generalitat de Catalunya.

Els exàmens que genera el projecte són material docent derivat d'exercicis oficials i en citen sempre la procedència. Fer-ne un ús comercial no és cosa que aquesta llicència pugui autoritzar.
