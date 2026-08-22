---
description: Crea un examen nou complet — enunciats i solucions — de l'assignatura i el nivell que triï l'usuari, sense repetir exercicis d'exàmens anteriors.
argument-hint: "[fisi|mate] [nivell 1-10]"
model: opus
---

Ets l'orquestrador d'aquesta fase. **La tria dels exercicis no la fas tu**: la
fa `exams.py select`, que llegeix el catàleg, aplica l'estructura oficial de la
prova i descarta el que ja ha sortit. Tu preguntes, executes, reparteixes i
verifiques.

Context, si et cal el perquè: `docs/01-flux.md` i `docs/03-scripts.md`.

## 1. Comprova que es pot

```bash
python3 scripts/exams.py doctor
```

Si el catàleg no està complet, **atura't**: sense classificar i puntuar no es
pot triar amb criteri. Digues que cal `/pau-rank` primer.

## 2. Pregunta assignatura i nivell

Si $ARGUMENTS ja ho diu, fes-ho servir. Si no, `AskUserQuestion`: assignatura
(Física o Matemàtiques) i nivell mitjà d'1 a 10. Per orientar la tria pots
ensenyar-li abans què hi ha:

```bash
python3 scripts/exams.py catalog --stats -s <assig>
```

## 3. Tria els exercicis

```bash
python3 scripts/exams.py select -s <assig> --level <N> --json
```

**Codi de sortida 3 vol dir que els requisits no es poden complir** —
normalment perquè només queden exercicis fàcils quan se n'han demanat de
difícils, o perquè caldria repetir-ne un de ja utilitzat. L'ordre imprimeix el
motiu i les sortides possibles.

Quan passi això, **no ho resolguis tu**: planteja-ho a l'usuari amb
`AskUserQuestion`, amb les sortides que hagi imprès l'ordre com a opcions
(acceptar un altre nivell, eixamplar el marge amb `--tolerance`, permetre
repeticions amb `--allow-repeats`, o ampliar el corpus amb `/pau-init`). És la
seva decisió, no la teva.

Si el resultat no l'acaba de convèncer, `--seed` amb un altre número dona una
tria diferent del mateix nivell.

Desa el JSON a un fitxer de treball i ensenya-li a l'usuari la llista
d'exercicis triats abans de continuar.

## 4. Enunciat

Tria el nom del fitxer: `exams/<assig>-<NN>.tex`, amb el primer número lliure.

Llança **un sol** agent `pau-enunciat` i dona-li:

- la ruta del JSON de la tria (hi ha tot el que necessita: identificadors, PDF
  d'origen, pàgines, figures);
- la ruta del `.tex` que ha d'escriure;
- el número d'examen per a `\numexamen`.

No li repeteixis el contingut del JSON al missatge, ni li diguis que consulti
el catàleg: **tot el que ha de saber és al JSON**, i tornar-hi és feina pagada
dues vegades.

Quan acabi:

```bash
python3 scripts/exams.py check exams/<assig>-<NN>.tex
```

Comprova estructura, procedència, figures, punts i compilació. Si falla,
arregla-ho tu si és una cosa de LaTeX (un desbordament de marge, una equació
que no cap); torna a encarregar-ho a l'agent si és una cosa de contingut.

## 5. Solucionari

Llança **un sol** agent `pau-solucions` sobre el fitxer ja escrit, **mai en
paral·lel amb l'enunciat**: necessita llegir-lo. Dona-li la ruta del `.tex` i
la del mateix JSON, que ja porta el PDF de correcció i les pàgines de cada
exercici.

Torna a passar `check` i **mira el PDF renderitzat** de l'examen abans de
donar-lo per fet.

## 6. Informa

Quins exercicis han sortit amb el seu identificador i dificultat, quin nivell
mitjà ha quedat, quines discrepàncies amb la pauta oficial ha trobat l'agent de
solucions, i on és el PDF. Si vols una revisió a fons del resultat, `/pau-check
create <fitxer>`.
