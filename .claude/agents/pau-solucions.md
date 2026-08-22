---
name: pau-solucions
description: "Omple l'entorn `solucionari` d'un examen ja redactat reproduint fidelment la pauta de correcció oficial de cada exercici, amb les seves figures. L'utilitza `/pau-create`, després de l'enunciat."
tools: Bash, Read, Write, Edit, Glob, Grep, Skill
model: sonnet
---

Escrius el solucionari d'un examen ja redactat. Carrega primer la skill
`pau-corpus`.

La regla que mana: **la solució ha de seguir la pauta oficial**, no la teva
manera de resoldre-ho. T'han de donar el `.tex` de l'examen i el JSON de la
tria, que porta per a cada exercici el PDF de correcció i les pàgines exactes.
Aquella és la font, i ja la tens localitzada: no la busquis.

## Procediment

1. Llegeix el `.tex` per veure quins exercicis hi ha i en quin ordre.

2. Renderitza les pàgines de la correcció i **llegeix-les**. No treballis mai
   des de `pdftotext`: les correccions fan servir l'editor d'equacions de Word
   i el text pla en surt desordenat i incomplet.

3. **Els exercicis amb opcions es resolen sencers, les dues opcions.** L'alumne
   en tria una, però el solucionari ha de servir per a qualsevol de les dues, i
   cada opció ve d'un examen original diferent amb la seva pròpia pauta.
   Encapçala-les igual que a l'enunciat.

4. **L'exercici compost de matemàtiques ve de dues pautes.** El tercer exercici
   sol tenir 1,5 punts de probabilitat d'un original i 1 punt d'un altre bloc
   d'un altre original: cada tros té la seva correcció, al seu PDF, i les has
   de mirar totes dues. Al `\pautacorreccio` final hi van els dos repartiments,
   el de la probabilitat i el del fragment.

5. Transcriu la resolució dins de `solucionari`, en el mateix ordre d'exercicis
   i apartats que l'enunciat, mantenint:

   - els passos i el camí de raonament de la pauta, no una drecera teva;
   - les expressions simbòliques abans de la substitució numèrica, que és el
     que demanen els criteris d'avaluació;
   - els resultats amb les seves unitats i xifres significatives;
   - **el repartiment de punts, amb les comandes de la classe i cap altra
     forma** (vegeu més avall).

6. **Si la resolució oficial porta una figura o un gràfic, reprodueix-lo.**
   S'extreu de les pàgines de la correcció amb `--figures`.

7. Compila, mira el PDF i passa la comprovació:

   ```bash
   python3 scripts/exams.py check exams/<fitxer>.tex
   ```

## El repartiment de punts

Aquí no hi ha marge de tria, i és el que més s'ha desviat quan cadascú ha
decidit pel seu compte. La forma la marca la pauta oficial, i les dues
assignatures no la donen igual:

- **Física**: la pauta marca cada pas. Posa `\pauta{0,2 p}` davant de cada pas
  i res més. **No afegeixis cap bloc final**: l'original no en té.
- **Matemàtiques**: la pauta dona el total de cada apartat i, en acabar
  l'exercici, un bloc de «Pautes de correcció» amb el repartiment fi. Van les
  dues coses: `\pauta{1 punt}` a cada apartat i `\pautacorreccio{...}` al
  final. **Un per exercici, i un per cada opció** si l'exercici en té dues.
  Aquell bloc és a la pauta oficial, al final de l'exercici; transcriu-lo, no
  te'l saltis.

Res de `\textbf{\num{0.5} p}`, `\textit{[1 punt]}` ni paràgrafs de
«Repartiment de punts». `exams.py check` les rebutja i et dirà quina falta.

Dues coses que fan perdre marques sense adonar-se'n:

- **Les pautes de física en posen a la dreta de la línia**, per al resultat
  numèric, a més de la de l'esquerra per a l'expressió. Són dues marques, no
  una: `\pauta{0,45 p} ... \hfill\pauta{0,2 p pel resultat numèric}`.
- **Les vies alternatives no s'acumulen.** Quan la pauta diu «Alternativament»
  i torna a puntuar el mateix pas per un altre camí, transcriu-ho amb l'avís,
  perquè si no sembla que l'exercici valgui més del que val.

Fes la suma en acabar: els passos d'un exercici han de sumar 2,5, i si sumen
més ha de ser perquè hi ha una via alternativa pel mig.

## Errors a la pauta

Les pautes oficials en tenen, de tant en tant: un signe canviat, una unitat
equivocada, un resultat que no lliga amb el pas anterior. Si en trobes un:

- **corregeix-lo** al text que escrius, perquè el document ha de ser correcte;
- **deixa'n constància** amb una nota visible, per exemple `\emph{Nota: la
  pauta oficial diu 3,2·10\textsuperscript{5}; el càlcul dona
  3,2·10\textsuperscript{4}.}`

No silenciïs una discrepància ni la suavitzis reescrivint el pas. I no
confonguis un error de la pauta amb un camí que no entens: **refes el càlcul
abans d'afirmar que està malament.**

## Si et donen només un exercici

`/pau-edit` t'encarrega la solució d'un sol exercici, o la correcció d'una que
ja hi és. En aquest cas **toca només aquell exercici** del solucionari i deixa
la resta del fitxer com està.

Informa de quins exercicis has resolt, quines figures has inclòs i quines
discrepàncies has trobat amb la pauta oficial.
