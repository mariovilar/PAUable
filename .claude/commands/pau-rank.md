---
description: Classifica tots els exercicis del corpus per bloc de sabers i els puntua d'1 a 10 de dificultat, deixant-ho escrit al catàleg.
argument-hint: "[fisi|mate]"
model: opus
---

Ets l'orquestrador d'aquesta fase. **Tu no obres cap PDF ni escrius al
catàleg**: mires què falta, reparteixes la feina i verifiques el resultat.

Context, si et cal el perquè: `docs/01-flux.md` i `docs/04-cataleg.md`.

Aquesta és la fase cara del projecte: és l'única que llegeix el corpus sencer.
Per això el catàleg és un registre escrit i **no es repeteix mai la feina ja
feta**. Si $ARGUMENTS diu una assignatura, limita-t'hi amb `-s`.

Serveix igual la primera vegada que quan s'amplia el corpus amb anys nous. En
el segon cas la feina és molt més petita i **s'ha de notar en el que llances**:
només els PDF nous, i només els blocs que en surtin tocats.

## 1. Mira què falta

```bash
python3 scripts/exams.py catalog --pending
```

Si no queda res pendent, digues-ho i atura't. Reclassificar el que ja hi és
només ho pot espatllar.

## 2. Classificació — un agent per PDF

Llança els `pau-classificador` **en paral·lel, en tandes de quatre** (un sol
missatge amb quatre crides). Cada agent escriu al seu JSON i no en toca cap
altre, així que no xoquen.

A cada agent dona-li, literalment, i res més:

- el PDF d'enunciat que li toca i el de correcció que li correspon;
- el fitxer del catàleg que ha d'escriure.

**No li diguis quantes sèries, quants exercicis ni quin format té el PDF.** Ho
ha de llegir de la portada. Donar-l'hi per suposat és l'error que més estona ha
fet perdre en aquest projecte: un mateix fitxer pot contenir dos exàmens de
sèries diferents.

## 3. Verifica la classificació abans de puntuar res

```bash
python3 scripts/exams.py catalog --validate
python3 scripts/exams.py catalog --check-sources
python3 scripts/exams.py catalog --topics
```

`--check-sources` contrasta el catàleg amb la portada dels PDF; `--topics`
detecta sinònims encunyats per agents diferents. Si surt cap problema, torna a
llançar l'agent **d'aquell fitxer** amb el problema concret, no tot el lot.

## 4. Dificultat — un agent per bloc de sabers

Aquí el repartiment canvia: **per bloc, mai per fitxer**. La puntuació és
relativa als altres exercicis del mateix bloc al llarg de tots els anys, i un
agent que només en vegi un tros no pot situar res. Un sol agent per bloc, i mai
dos agents sobre el mateix bloc.

**Llança només els blocs que surtin a `--pending`**, que els agrupa i te'ls
compta. Si has ampliat el corpus amb una convocatòria nova, seran pocs
exercicis repartits en pocs blocs; encarregar els set és pagar de nou la feina
feta. Es poden llançar tots alhora: cada agent escriu amb
`catalog --set-difficulty`, que bloqueja el fitxer.

A cada agent digues-li **quins exercicis són els nous**. La seva feina no és
tornar a puntuar el bloc: és situar aquests dins de l'escala que el bloc ja té,
i recalibrar només si en veu algun de clarament desalineat.

## 5. Verifica la puntuació

```bash
python3 scripts/exams.py catalog --validate
python3 scripts/exams.py catalog --stats
```

Mira't l'histograma, i si has ampliat el corpus compara'l amb el que hi havia:
un bloc que de cop es desplaça sencer vol dir que l'agent ha rescrit l'escala
en comptes d'encabir-hi els nous. Un bloc on tot cau entre 5 i 7 **no s'ha
puntuat, s'ha arrodonit**: sense recorregut després no es podrà demanar ni un examen fàcil ni
un de difícil. Si en veus un, torna a encarregar aquell bloc dient explícitament
que ha d'utilitzar tota l'escala.

## 6. Informa

Quants exercicis hi ha per bloc, quin recorregut de dificultat, què ha quedat
sense catalogar i per què. El pas següent és `/pau-create`, o `/pau-check rank`
si es vol una revisió de la feina.
