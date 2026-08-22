# Les comandes

Cinc comandes cobreixen tot el flux. Es criden des de Claude Code amb la barra:
`/pau-init`, `/pau-rank`, `/pau-create`, `/pau-edit`, `/pau-check`.

Es diuen `pau-*` i no `init`, `rank`… perquè `/init` ja és una comanda de Claude
Code i el xoc seria confús.

Cada comanda **orquestra**: la porta la sessió principal, que és qui pot
preguntar a l'usuari, i reparteix la feina a subagents. Els fitxers són a
`.claude/commands/`.

---

## `/pau-init [anys] [convocatòria]`

Prepara el projecte de zero.

1. Comprova l'entorn amb `doctor`; si falta una eina, s'atura.
2. Pregunta de quins anys i quina convocatòria vols els exàmens.
3. Els baixa amb `exams.py download`.
4. Mira amb `exams.py temari` quins temaris falten o han quedat enrere, i en
   refà els que calgui amb un agent `pau-temari` per assignatura.
5. Compila `tex/exemple.tex` per verificar que LaTeX està bé.

**També és la comanda que posa el temari al dia quan canvia la normativa.**
Torna-la a executar cada cop que actualitzis `data/info/`: refarà els temaris
que ja no corresponguin al material que hi ha.

**Sobre els anys.** Es pot demanar de 2021 (el primer amb aquesta nomenclatura)
fins a l'any en curs. Més corpus vol dir més exercicis per triar i exàmens menys
repetitius, però també més estona i més cost a `/pau-rank`.

Les línies **«no disponible» són normals**: no totes les combinacions d'any i
convocatòria existeixen, i la variant `_tei` només surt alguns anys. Un
«error», en canvi, sí que és un problema.

---

## `/pau-rank [fisi|mate]`

Classifica i puntua tot el corpus que encara no ho estigui.

1. `catalog --pending` diu què falta.
2. Un agent `pau-classificador` **per PDF**, en tandes de quatre.
3. Verificació: `--validate`, `--check-sources`, `--topics`.
4. Un agent `pau-dificultat` **per bloc de sabers**.
5. Verificació: `--validate`, `--stats`.

És idempotent: el que ja té fitxer al catàleg no es torna a fer. **Serveix
igual per ampliar el corpus**: quan hi afegeixis una convocatòria nova amb
`/pau-init`, torna a executar `/pau-rank` i només es classificaran els PDF nous
i es puntuaran els blocs que en surtin tocats. La feina és petita, i
`catalog --pending` te la desglossa per bloc.

**Mira't `--stats` al final.** Un bloc on totes les dificultats cauen entre 5 i
7 no s'ha puntuat, s'ha arrodonit, i després no es podrà demanar ni un examen
fàcil ni un de difícil.

---

## `/pau-create [fisi|mate] [nivell]`

Crea un examen complet.

1. Pregunta assignatura i nivell mitjà (1–10).
2. `exams.py select` tria els exercicis i n'ensenya la llista.
3. Un agent `pau-enunciat` transcriu els enunciats a `exams/<assig>-<NN>.tex`.
4. `exams.py check` verifica.
5. Un agent `pau-solucions` omple el solucionari.
6. `check` altra vegada, i es mira el PDF.

**Si els requisits no es poden complir**, `select` s'atura amb codi 3 i diu per
què: potser el nivell demanat no és possible amb el que queda, o potser caldria
repetir un exercici ja utilitzat. La comanda t'ho planteja i esperes que
decideixis. Les sortides solen ser: acceptar un altre nivell, eixamplar el
marge (`--tolerance`), permetre repeticions (`--allow-repeats`) o ampliar el
corpus amb `/pau-init`.

Si la tria no t'agrada, `--seed` amb un altre número en dona una altra del
mateix nivell.

---

## `/pau-edit <examen> <què vols canviar>`

Canvia un exercici d'un examen que ja existeix, sense refer-lo sencer.

1. Entén què vols canviar; el que falti, ho pregunta.
2. `exams.py select --replace` tria el recanvi, o valida el que hagis dit tu.
3. Un agent `pau-enunciat` refà **només aquell exercici**.
4. Un agent `pau-solucions` en refà la solució.
5. `check` i cop d'ull al PDF.

Què li pots demanar:

| Encàrrec | Què passa |
|---|---|
| «canvia l'exercici 2» | En busca un d'equivalent en dificultat i bloc. |
| «canvia l'exercici 2 per l'X» | Valida que X hi encaixi i el posa. |
| «l'exercici 2 és massa difícil» | En busca un del nivell que diguis. |
| «canvia l'opció B del 4» | Només aquella opció, respectant el bloc de l'altra. |
| «canvia el fragment d'anàlisi del 3» | Només aquell component de l'exercici compost. |
| «la solució del 3 està malament» | No toca l'exercici: només el solucionari. |
| «falta la figura del 2» | Ni exercici ni solució: només allò. |

El recanvi respecta la posició dins de l'estructura oficial (bloc, opcions,
compost) i no repeteix res que hagi sortit en un altre examen. Si el que demanes
no es pot fer, l'ordre s'atura amb codi 3 i t'ho planteja.

## `/pau-check rank|create|estructura [objectiu]`

Revisa feina ja feta. Sempre en dues meitats, i **mai barrejades**: primer el
que es pot comprovar amb una ordre, que no costa res; després només el que
necessita criteri.

**`rank`** passa `--validate`, `--check-sources`, `--stats` i `--topics`, i
després llança un `pau-revisor` per bloc amb una **mostra** de sis exercicis
per contrastar-los amb els PDF. Una mostra és suficient: si en surten errors,
val la pena refer el bloc; si no, revisar-ho tot no compensa.

**`create`** passa `exams.py check` sobre l'examen i després llança un
`pau-revisor` que compara cada enunciat amb l'original i cada solució amb la
pauta.

**`estructura`** no revisa feina teva: revisa si el projecte s'ha quedat
enrere. Contrasta `BLOCKS`, `EXAM_PLAN` i els punts de `config.py` amb
l'estructura oficial de `data/info/`, i informa de les diferències sense tocar
res. És el que toca quan `doctor` avisa que el material oficial ha canviat.

El revisor **informa, no arregla**. Una correcció silenciosa és pitjor que
l'error, perquè ningú se n'assabenta.
