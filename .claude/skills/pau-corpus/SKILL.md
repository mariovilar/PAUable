---
name: pau-corpus
description: Coneixement operatiu del corpus d'exàmens de les PAU d'aquest projecte — on són els PDF, com llegir-los de manera fiable, com canvia el format segons l'any, l'esquema del catàleg d'exercicis i les convencions LaTeX de la classe `examen`. Carrega-la abans de classificar exercicis, puntuar-ne la dificultat, o escriure un enunciat o un solucionari.
---

# El corpus de les PAU

Aquesta skill és el manual de treball dels agents. La visió de conjunt del flux
és a `docs/01-flux.md`; aquí hi ha només el que cal per fer la feina.

## Què hi ha i on

```
data/pdfs/<assig>/<any>/pau_<assig><aa><conv><tipus>[_tei].pdf
```

`<assig>` és `fisi` o `mate`; `<conv>` és `j` (juny) o `s` (setembre); `<tipus>`
és `l` (enunciat) o `p` (correcció). La variant `_tei` és una sèrie addicional
que no existeix tots els anys.

**Cada enunciat té la seva correcció al mateix directori**: canvia la `l` final
per una `p`. `pau_fisi25jl.pdf` → `pau_fisi25jp.pdf`. Els fitxers del 2026 fan
servir `t` en comptes de `p` i no vénen de selecat.cat.

Material oficial de referència a `data/info/fis/` i `data/info/mate/`:
estructura de la prova, criteris d'avaluació, currículum i exàmens d'exemple.

## L'estructura de la prova no és sempre la mateixa

**No hi ha dos formats: n'hi ha tants com reformes.** El projecte en coneix bé
dos perquè són els del corpus que ha llegit, però les PAU existeixen des de
molt abans i cada reforma curricular n'ha canviat alguna cosa. **Llegeix sempre
la portada i les instruccions del PDF que tinguis a les mans** en comptes de
deduir l'estructura de l'any.

Els que surten al corpus actual, que ja són quatre i no dos:

| Assignatura | Anys | Portada | Bloc temàtic |
|---|---|---|---|
| Física | 2021–2022 | «Responeu a QUATRE dels **vuit** problemes», `P1)`…`P8)` | **No consta** |
| Física | 2023–2024 | «Responeu a QUATRE dels **set** problemes», `P1)`…`P7)` | **No consta** |
| Matemàtiques | 2021–2024 | «Responeu a QUATRE de les **sis** qüestions», `1.`…`6.` | **No consta** |
| Totes dues | 2025– | «Consta de QUATRE exercicis obligatoris» | **Escrit al títol**, a física |

Que física passés de vuit problemes a set entre el 2022 i el 2023 és
exactament per què no t'has de refiar de l'any: **la portada mana**.

Des del 2025 alguns exercicis ofereixen dues opcions (A o B); quins, varia
entre sèries. Cada opció és un exercici independent del catàleg.

**Un PDF pot contenir més d'un examen.** Les convocatòries de juny de
2021–2024 porten dues sèries en un sol fitxer de 32 pàgines. Compta i comprova;
no ho donis per suposat.

**Un exercici d'un currículum anterior pot avaluar coses que avui no entren.**
Si trobes un exercici que no encaixa en cap dels blocs vigents, **no el forcis
a entrar-hi**: deixa'l sense catalogar i digues-ho. Els blocs són els de
`BLOCKS`, que surten del currículum que hi ha ara a `data/info/`.

## Com llegir un PDF: sempre renderitzant

**No et refiïs de `pdftotext` per al contingut.** A matemàtiques les fórmules
són imatges incrustades i el text les perd sense avisar: `Considereu la funció
f(x)=(x²−2x)/(x−1)` s'extreu com a `Considereu la funció .`. Les correccions de
física fan servir l'editor d'equacions de Word i surten desordenades.

```bash
python3 scripts/exams.py pdf data/pdfs/mate/2025/pau_mate25jl.pdf --pages 2-5 --render
```

`--pages` accepta llistes no contigües (`2,4,6`, `2-4,8`): **demana-les totes en
una sola crida**. Imprimeix els PNG a `build/pages/<nom>/`; obre'ls amb Read.

El text pla només serveix per orientar-te sobre quines pàgines mirar:

```bash
python3 scripts/exams.py pdf <fitxer> --pages 2-5 --text
```

## Figures

S'extreuen a la seva resolució original, que és la millor disponible:

```bash
python3 scripts/exams.py pdf data/pdfs/fisi/2025/pau_fisi25jl.pdf \
    --pages 6 --figures --out data/figures/fisi/2025
```

També recull logotips i caixes decoratives: **mira cada PNG amb Read** i
queda't només amb la figura de l'exercici. Les figures de 2021–2023 estan a
72 ppp i es veuen bastes; és el que hi ha.

Des del LaTeX, amb la ruta relativa a `data/figures/`, que ja és al
`\graphicspath`:

```latex
\includegraphics[width=.6\linewidth]{fisi/2025/pau_fisi25jl-p06-000.png}
```

## Codis de bloc

Física: `camp-gravitatori`, `camp-electromagnetic`, `vibracions-ones`,
`moderna`. Matemàtiques: `analisi`, `algebra-geometria`, `probabilitat`.

Són els que valida el catàleg; qualsevol altre el fa fallar. Surten de `BLOCKS`
a `scripts/pau/config.py`, amb el nom oficial que s'imprimeix a l'examen.

## El catàleg

Un JSON per PDF d'enunciat, a `data/catalog/<assig>/<nom-del-pdf>.json`:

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
      "difficulty": null,
      "difficulty_rationale": null
    }
  ]
}
```

- `id`: `<assig>-<any>-<conv>-s<sèrie>-e<número>[-a|-b]`, en minúscules. **La
  sèrie es llegeix de la portada del PDF**, que sempre diu «Sèrie N».
- `format`: el que diu la portada sobre quants exercicis hi ha i si es trien,
  en una etiqueta curta. No hi ha llista tancada: si el document diu una cosa
  que no has vist mai, escriu-la tal com és.
- `statement_pages` i `solution_pages`: pàgines **del PDF**, tal com les vol
  `--pages`, no els números impresos al peu.
- `difficulty` i `difficulty_rationale`: els omple l'agent de dificultat, i
  **només** amb `catalog --set-difficulty`, que escriu amb el fitxer bloquejat.
  En classificar, deixa'ls a `null`.

```bash
python3 scripts/exams.py catalog --validate      # esquema, blocs, ids, rang
python3 scripts/exams.py catalog --check-sources # contrasta amb els PDF
python3 scripts/exams.py catalog --topics        # vocabulari i possibles duplicats
python3 scripts/exams.py catalog --list -s fisi --block camp-gravitatori
```

**Valida sempre després d'escriure.**

## La classe `examen`

Els exàmens són fitxers `.tex` a `exams/`:

```latex
\documentclass{examen}
\assignatura{fisi}      % codi, no nom
\numexamen{1}

\begin{document}
\temarioficial
\newpage

\begin{preguntes}
\question \blocexercici[fisi-2023-j-s1-e1]{Camp gravitatori}
Enunciat...
\begin{parts}
\part[1.25] Primer apartat.
\part[1.25] Segon apartat.
\end{parts}
\end{preguntes}

\begin{solucionari}
...
\end{solucionari}
\end{document}
```

`preguntes` **tanca sola cada pregunta**: hi posa el `\droptotalpoints` i el
salt de pàgina abans de la següent. No els escriguis a mà. `solucionari` comença
en pàgina nova i desapareix sencer amb l'opció de classe `nosolucions`.

### Els punts: on van

La classe `exam` **suma** els punts de la pregunta i els dels seus apartats. Un
`\question[2.5]` amb dos `\part[1.25]` val 5, no 2,5. Per tant:

- exercici amb apartats: `\question` **sense** puntuació, punts als `\part`;
- exercici amb opcions: `\question[2.5]` **amb** puntuació, i els apartats de
  cada opció amb `\puntsapartat{1.25}`, que imprimeix sense sumar.

### Procedència

No s'escriu a mà: es passa l'identificador del catàleg i la classe en dedueix
l'any, la convocatòria, la sèrie i el número original.

```latex
\question \blocexercici[fisi-2023-j-s1-e1]{Camp gravitatori}
```

surt com «Camp gravitatori» a l'esquerra i «*PAU juny 2023, sèrie 1, exercici
1*» a la dreta. Si l'identificador no té la forma correcta, avisa per registre.

### Exercicis amb dues opcions

```latex
\question[2.5] \blocexercici{Camp electromagnètic}
\begin{opcions}
  \opcio[fisi-2021-j-s2-e4] Enunciat de la primera opció.
  \begin{parts}
    \part Primer apartat. \puntsapartat{1.25}
    \part Segon apartat. \puntsapartat{1.25}
  \end{parts}
  \opcio[fisi-2021-s-s1-e2] Enunciat de la segona opció.
  ...
\end{opcions}
```

`\opcio` numera les opcions com a A i B tot sol.

### Exercicis compostos (el tercer de matemàtiques)

El tercer exercici de matemàtiques són 1,5 punts de probabilitat i 1 punt d'un
altre bloc, **dins del mateix exercici**. Es pot muntar de dues maneres:

- amb dos exercicis del corpus, els apartats de probabilitat d'un i un apartat
  d'1 punt de l'altre;
- amb un de sol dels exàmens del 2025 endavant, que ja el porten compost.

En els dos casos l'apartat de l'altre bloc es marca amb `\apartatbloc`, que en
diu el bloc i, si ve d'un altre exercici, la procedència:

```latex
\part[1] \apartatbloc[mate-2022-j-s2-e6]{Anàlisi}
Al pati d'una escola es vol crear una àrea de joc de...
```

Sense argument opcional (`\apartatbloc{Anàlisi}`) quan el fragment ve del mateix
exercici que la resta.

### El solucionari: sempre amb les comandes de la classe

Els encapçalaments i la puntuació **no s'escriuen a mà**. Hi va haver una època
en què cada examen s'inventava la seva convenció i el solucionari va acabar amb
mitja dotzena de maneres de dir el mateix; `exams.py check` ara les rebutja.

```latex
\begin{solucionari}
\solucio{Camp gravitatori}        % -> Exercici 1. Camp gravitatori
\solucioapartat{a}\pauta{1,25 p}  % -> a)  [1,25 p]
...
\solucioopcio                     % -> Opció A
\end{solucionari}
```

`\solucio` numera sol i reinicia el comptador d'opcions: així el solucionari no
pot dir «Exercici 3» on l'enunciat en diu 4. El nom del bloc és el mateix que a
l'enunciat.

**La puntuació sempre amb `\pauta` o amb `\pautacorreccio`**, i mai amb
`\textbf{...}`, `\textit{[1 punt]}` ni un paràgraf de «Repartiment de punts» o
«Pautes de correcció». Quina de les dues formes toca no és una tria teva: és
com ho dona la pauta oficial, i les dues assignatures no ho donen igual.

- **Física**: la pauta marca cada pas. `\pauta{0,2 p}` davant de cada pas, i
  prou. No hi ha bloc final perquè l'original no en té; no te'l inventis.
- **Matemàtiques**: la pauta dona el total de cada apartat sota el seu títol i
  el repartiment fi en un bloc de «Pautes de correcció» en acabar l'exercici.
  Van les dues coses: `\pauta{1 punt}` a cada apartat i `\pautacorreccio{...}`
  al final, **un per exercici, i un per cada opció** si l'exercici en té dues.

`exams.py check` ho comprova segons l'assignatura i rebutja les formes
escrites a mà. Si una pauta oficial de matemàtiques no porta bloc final —encara
no n'hem vist cap—, digues-ho al teu informe en comptes d'inventar-te'l.

### Comprovar

```bash
latexmk -pdf exams/<fitxer>.tex          # el PDF surt a build/
python3 scripts/exams.py check exams/<fitxer>.tex
```

`check` comprova estructura, procedència, figures, punts i marges. Ha de passar
net. I **mira el PDF renderitzat**: un examen que compila però surt desmaquetat
no serveix.

Les unitats, amb `siunitx`
(`\SI{6.67e-11}{\newton\meter\squared\per\kilo\gram\squared}`), que ja està
carregat amb coma decimal.
