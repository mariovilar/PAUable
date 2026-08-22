# La classe `examen`

Els exàmens són fitxers `.tex` a `exams/` que fan servir la classe `examen`, que
viu a `tex/` i embolcalla la classe [`exam`](https://ctan.org/pkg/exam).

```latex
\documentclass{examen}
\assignatura{fisi}      % codi, no nom: fisi o mate
\numexamen{1}

\begin{document}
\temarioficial
\newpage

\begin{preguntes}
\question \blocexercici[fisi-2023-j-s1-e1]{Camp gravitatori}
Enunciat de l'exercici...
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

## Compilar

```bash
latexmk -pdf exams/fisi-01.tex     # des de l'arrel
cd exams && latexmk -pdf fisi-01.tex   # o des de la carpeta
```

Les dues funcionen, i **el PDF va sempre a `build/` de l'arrel**. Això importa
perquè el botó de compilar de l'editor treballa al directori del fitxer obert,
que per als exàmens és `exams/`.

Perquè funcioni des dels dos llocs fan falta tres coses, i les tres són fàcils
de trencar sense adonar-se'n:

- **`latexmkrc` es troba a si mateix.** `latexmk` llegeix el fitxer de
  configuració del directori de treball i no en busca cap més amunt, així que
  no pot donar per fet que «.» és l'arrel: la reconeix per `tex/examen.cls`,
  que hi és sempre. La sortida i el `TEXINPUTS` són després rutes absolutes.
- **`exams/latexmkrc`** no fa res més que carregar el de l'arrel. És l'única
  manera que `latexmk` el llegeixi quan es treballa des d'aquella carpeta.
- **Les figures van al `TEXINPUTS`**, no només al `\graphicspath`, que és
  relatiu al directori de treball. `\graphicspath` hi manté les dues rutes
  possibles com a xarxa de seguretat, però qui les troba de debò és el
  `TEXINPUTS` absolut.

A l'editor, `.vscode/settings.json` hi posa dues coses més: `outDir` apuntant a
`%WORKSPACE_FOLDER%/build` (amb `%DIR%` seria `exams/build/`, que no és on el
deixa `latexmk`) i `rootFile.indicator` a `\documentclass`, perquè cada examen
és el seu propi document i el que has de compilar és el que tens obert.

## Els fitxers

| Fitxer | Què hi ha |
|---|---|
| `examen.cls` | Punt d'entrada: opcions de classe i càrrega dels paquets. |
| `examen-metadades.sty` | Assignatura, número d'examen, nivell, curs, data. |
| `examen-tipografia.sty` | Idioma, fonts, `siunitx`, `graphicx`. |
| `examen-format.sty` | Capçaleres, peus i caixa de text. |
| `examen-punts.sty` | Puntuació i taula de qualificacions. |
| `examen-estructura.sty` | Els entorns d'alt nivell: `preguntes`, `opcions`, `solucionari`, `\blocexercici`, `\apartatbloc`, `\procedencia`, `\solucio`, `\pauta`. |
| `exemple.tex` | Examen mínim que exercita la classe sencera —enunciat, opcions i solucionari— i serveix de prova de la instal·lació. Val 5 punts: és mig examen. |

Opcions de classe:

- `solucions` / `nosolucions` — mostra o amaga tot el solucionari. Amb
  `nosolucions`, el paquet `comment` se'l menja sencer: el mateix fitxer serveix
  per a l'examen de l'alumne i per al del professor.
- `taula` / `notaula` — taula de qualificacions al final de les preguntes.

Qualsevol altra opció es passa tal qual a `exam`.

## Els punts: la trampa

**La classe `exam` suma els punts de la pregunta i els dels seus apartats.** Un
`\question[2.5]` amb dos `\part[1.25]` val 5, no 2,5. Per tant:

- exercici amb apartats: `\question` **sense** puntuació, punts als `\part`;
- exercici amb opcions: `\question[2.5]` **amb** puntuació, i els apartats de
  cada opció amb `\puntsapartat{1.25}`, que imprimeix la puntuació sense
  sumar-la. Si els `\part` de les dues opcions comptessin, l'examen sumaria
  12,5 en comptes de 10.

`exams.py check` ho verifica llegint el total del fitxer auxiliar.

## Cada pregunta es tanca sola

L'entorn `preguntes` posa a cada exercici el seu `\droptotalpoints` i un salt de
pàgina abans del següent. **No els escriguis a mà**: sortirien duplicats.

El salt va *abans* de la pregunta següent i no després de cada una: si anés
després, l'última en generaria un de sobrer i la taula de qualificacions
quedaria en una pàgina sola.

(El nom `\droptotalpoints` enganya: **imprimeix** el bloc del total allà on el
poses, no el suprimeix.)

## La procedència

Cada exercici reutilitzat diu de quin examen surt, i **no s'escriu a mà**: es
passa l'identificador del catàleg i la classe en dedueix la resta.

```latex
\question \blocexercici[fisi-2023-j-s1-e1]{Camp gravitatori}
```

surt com **Camp gravitatori** a l'esquerra i *PAU juny 2023, sèrie 1, exercici
1* a la dreta, a la mateixa línia. Es deriva de l'identificador precisament
perquè no pugui divergir del catàleg; si algú n'escriu un de mal format, la
compilació avisa per registre en comptes d'imprimir una cosa a mitges.

## Exercicis amb dues opcions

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

`\opcio` numera les opcions com a A i B tot sol, i cada opció porta la seva
procedència perquè vénen d'exàmens diferents.

Dins de `opcions`, `\label` queda desactivat: les dues opcions tenen apartats
(a), (b) i `exam` els etiqueta amb el mateix nom, de manera que xocarien. Aquests
apartats no es referencien mai.

## Exercicis compostos

El tercer exercici de matemàtiques són 1,5 punts de probabilitat i 1 punt d'un
altre bloc dins del mateix exercici. L'apartat que ve de l'altre bloc es marca
amb `\apartatbloc`, que en diu el bloc i, quan ve d'un altre exercici del
corpus, la procedència:

```latex
\part[1] \apartatbloc[mate-2022-j-s2-e6]{Anàlisi}
Al pati d'una escola es vol crear una àrea de joc de...
```

Sense l'argument opcional quan el fragment ve del mateix exercici que la resta,
cosa que passa amb els originals del 2025 endavant, que ja el porten compost.

## El solucionari

Els encapçalaments i la puntuació els posa la classe:

```latex
\begin{solucionari}
\solucio{Camp gravitatori}        % -> Exercici 1. Camp gravitatori
\solucioapartat{a}\pauta{1,25 p}  % -> a)  [1,25 p]
...
\solucioopcio                     % -> Opció A
\end{solucionari}
```

`\solucio` numera sol i reinicia el comptador d'opcions, de manera que el
solucionari no pot dir «Exercici 3» on l'enunciat en diu 4.

La puntuació té dues formes, i **no n'hi ha cap tercera**:

- `\pauta{0,5 p}` marca un pas concret, com fan les pautes de física;
- `\pautacorreccio{...}` és el bloc final de «Pautes de correcció», com fan les
  de matemàtiques.

Quina toca no és una tria d'estil: és com ho dona la pauta oficial, i les dues
assignatures no ho donen igual. Les de física marquen cada pas i no tenen bloc
final; les de matemàtiques donen el total de cada apartat **i** el repartiment
fi en acabar l'exercici, i llavors hi van les dues coses —un `\pautacorreccio`
per exercici, i un per cada opció si l'exercici en té dues.

`exams.py check` ho comprova segons l'assignatura.

`check` rebutja també les formes escrites a mà que van sortir abans que la
classe portés aquestes comandes: `\textbf{\num{0.5} p}`, `\textit{[1 punt]}`,
un paràgraf de «Repartiment de punts.» i companyia.

## Detalls que van costar de trobar

- **`amsmath` sempre abans de `newtxmath`**, o la compilació peta.
- **La ela geminada.** Els PDF de les PAU l'escriuen amb el caràcter `ŀ`
  (U+0140), que la codificació T1 no coneix. Com que el text es copia dels
  enunciats, la classe el declara un cop en comptes de corregir-lo a cada
  examen.
- **El solucionari no restaura l'indicador en tancar-se.** La darrera pàgina es
  compon al final del document, quan l'entorn ja s'ha tancat; si es restaurés,
  aquell full recuperaria el peu de «pregunta que continua».

## La coma decimal

Tots els punts surten amb coma, com toca en català: els del marge, els dels
apartats, el total de cada pregunta i les cel·les de la taula de
qualificacions.

Els dos últims van costar. Surten del fitxer auxiliar, on el número **s'ha de
desar amb punt** perquè LaTeX el pugui tornar a llegir, i `exam` els expandeix
dins d'un `\edef` en construir la taula. Per això no hi serveix `\num` de
`siunitx`, que no és expandible: l'intent falla amb «You can't use `\let' after
`\the'».

La solució són dos lectors de tokens purament expandibles a
`examen-punts.sty`, un en cada sentit:

- `\examen@coma` passa de `2.5` a `2,5` i deixa `10` com està. S'aplica a
  `\pointsofquestion` i companyia, que és d'on surten el total i les cel·les.
- `\examen@punt` fa el camí invers, i el fan servir els comptadors.

El segon no és simetria per gust. **La taula va acumulant el seu total amb els
mateixos valors que imprimeix**: si el que en surt amb coma no hi pogués tornar
a entrar, `\fpeval` llegiria `(2,5)` com una parella de números i la
compilació petaria amb «Arguments in round((20000, 50000), 0) are in...».
