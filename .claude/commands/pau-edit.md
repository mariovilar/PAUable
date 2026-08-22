---
description: Canvia un exercici d'un examen ja fet — el que diguis tu o un d'equivalent que es busca sol — i en refà l'enunciat i la solució.
argument-hint: "<examen> <què vols canviar>"
model: opus
---

Modifiques un examen que ja existeix. **No el refàs sencer**: toques només el
que calgui i deixes la resta com està.

Context, si et cal el perquè: `docs/02-comandes.md`.

## 1. Entén l'encàrrec

$ARGUMENTS. Necessites saber tres coses; si en falta alguna, pregunta-la amb
`AskUserQuestion` en comptes de suposar-la:

- **quin examen** (`exams/<assig>-<NN>.tex`);
- **quin exercici**, i si l'exercici té dues opcions o és compost, **quina
  part** d'aquell exercici;
- **què hi ha de passar**.

Les coses que et poden demanar, i què fa cadascuna:

| Encàrrec | Què has de fer |
|---|---|
| «canvia l'exercici 2» | Buscar-ne un d'equivalent i refer enunciat i solució. |
| «canvia l'exercici 2 per l'X» | Validar que X hi encaixa i refer enunciat i solució. |
| «l'exercici 2 és massa difícil» | Buscar-ne un del nivell que et diguin (`--level`). |
| «canvia l'opció B del 4» | Igual, però només aquella opció. |
| «canvia el fragment d'anàlisi del 3» | Igual, però només aquell component. |
| «la solució del 3 està malament» | **No canviïs l'exercici**: només el solucionari. Salta al pas 4. |
| «falta la figura del 2», una errata | **No canviïs l'exercici**: arregla-ho i prou. |

## 2. Tria el recanvi

```bash
python3 scripts/exams.py select --replace exams/<fitxer>.tex --question <N> \
    [--which A|B|1|2] [--with <id>] [--level <1-10>] --json
```

L'ordre sap quina posició ocupa l'exercici dins de l'estructura oficial i què
hi pot anar: comprova el bloc, que no hagi sortit en cap altre examen, i —a
física— que les dues opcions siguin del mateix bloc. Sense `--with` proposa
cinc candidats ordenats per proximitat de dificultat.

**Codi de sortida 3 vol dir que no es pot fer tal com s'ha demanat.** Ensenya
el motiu i les sortides a l'usuari i deixa que decideixi; no ho resolguis tu.

Si l'ordre proposa candidats, **ensenya'ls i deixa que triï** tret que t'hagin
dit explícitament que triïs tu.

## 3. Refés l'enunciat

Llança **un** agent `pau-enunciat` amb el JSON del recanvi i la instrucció
explícita que **toqui només aquell exercici** del fitxer, no la resta.

```bash
python3 scripts/exams.py check exams/<fitxer>.tex
```

## 4. Refés la solució

Llança **un** agent `pau-solucions` sobre el mateix fitxer, també amb
l'encàrrec limitat a aquell exercici. Si l'encàrrec era només la solució, aquest
és l'únic pas.

Torna a passar `check` i **mira el PDF renderitzat** de la pàgina que has
tocat.

## 5. Informa

Què ha sortit, què ha entrat, amb quina dificultat, i com queda el nivell mitjà
de l'examen. Si el canvi el desequilibra molt, digues-ho.
