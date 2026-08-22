---
description: "Revisa la feina ja feta — «rank» comprova el catàleg contra els PDF originals, «create» comprova un examen generat contra els seus enunciats i pautes, «estructura» comprova el codi contra la normativa vigent."
argument-hint: "rank|create|estructura [assignatura|fitxer]"
model: opus
---

Revises. Argument: $ARGUMENTS. `rank` i `create` revisen feina que ha fet el
projecte; `estructura` revisa si el projecte s'ha quedat enrere respecte de la
normativa vigent.

La revisió té dues meitats i **no s'han de barrejar**: el que es pot comprovar
amb una ordre no es paga a cap model. Executa sempre primer la part
determinista i només encarrega a un agent el que necessita criteri.

Context, si et cal el perquè: `docs/06-agents.md`.

## `rank` — revisar el catàleg

Determinista:

```bash
python3 scripts/exams.py catalog --validate
python3 scripts/exams.py catalog --check-sources
python3 scripts/exams.py catalog --stats
python3 scripts/exams.py catalog --topics
```

Amb criteri: llança agents `pau-revisor` **un per bloc de sabers**, i a cadascun
dona-li una **mostra de sis exercicis** d'aquell bloc, repartits per anys i per
dificultat (un dels més baixos, un dels més alts, quatre del mig), amb el seu
identificador, el PDF i les pàgines. Han de comprovar tres coses i prou:

1. que el bloc assignat sigui el correcte;
2. que les pàgines de l'enunciat i de la correcció siguin les que diuen;
3. que la dificultat sigui coherent amb la dels altres exercicis de la mostra.

Una mostra és suficient: si en surten errors, val la pena tornar a encarregar
el bloc sencer; si no en surt cap, revisar-ho tot no compensa el que costa.

## `create` — revisar un examen

Determinista, sobre el fitxer indicat o `--all`:

```bash
python3 scripts/exams.py check exams/<fitxer>.tex
```

Amb criteri: llança **un** `pau-revisor` per examen, amb la llista d'exercicis i
els seus PDF d'origen, perquè comprovi el que cap ordre pot comprovar:

1. que cada enunciat digui el mateix que l'original, amb les mateixes dades;
2. que cada solució segueixi la pauta oficial i no una drecera pròpia;
3. que els resultats numèrics quadrin;
4. que les figures que surten siguin les de l'exercici.

## `estructura` — revisar el codi contra la normativa

Això no revisa feina teva: revisa si **el projecte s'ha quedat enrere**.
`BLOCKS`, `EXAM_PLAN` i els punts de `config.py` són la normativa transcrita a
codi, i les PAU la canvien de tant en tant.

Determinista:

```bash
python3 scripts/exams.py temari
```

Si diu que `data/info/` ha canviat des que es va revisar `config.py`, hi ha
feina; si no, digues-ho i acaba, que no cal pagar cap agent.

Amb criteri: un `pau-revisor` per assignatura, amb l'estructura de la prova de
`data/info/<assig>/estructura_*.pdf` i el bloc corresponent de `config.py`.
Que contrasti, punt per punt:

1. **els blocs de sabers**: quins són, com es diuen i en quin ordre surten;
2. **quants exercicis** té la prova i **quants punts** val cadascun;
3. **quins ofereixen dues opcions**, i si les dues han de ser del mateix bloc;
4. **si algun exercici és compost**, i amb quin repartiment de punts;
5. si els criteris de correcció encara donen els punts de la mateixa manera
   (a física, pas a pas; a matemàtiques, amb un bloc final).

**El revisor no toca `config.py`.** Informa, i decideixes tu amb l'usuari.

Si hi ha canvis de veritat, digues-li'n l'abast abans que toqui res:

- canviar **`EXAM_PLAN`** afecta els exàmens nous i prou;
- canviar **`BLOCKS`** invalida el catàleg sencer, perquè cada exercici hi
  està classificat pel codi de bloc. Vol dir migrar els JSON o tornar a fer
  `/pau-rank`, que és la fase cara;
- els exàmens ja generats segueixen l'estructura antiga i `exams.py check` els
  començarà a donar per dolents. No és un error d'ells: és que la prova ha
  canviat.

Un cop revisat i decidit, es posa al dia l'empremta:

```bash
python3 scripts/exams.py temari --empremtes   # i es copia a REVISED_INFO
```

Fer-ho **sense haver revisat res** és el que trenca el mecanisme: l'empremta
diu «això ja s'ha mirat».

## Informa

Separa el que ha fallat determinísticament del que ha trobat el revisor, i
digues què has arreglat i què deixes obert. **No arreglis res sense dir-ho.**
