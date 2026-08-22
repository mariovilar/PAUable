---
description: "Prepara el projecte de zero: comprova l'entorn, baixa els exàmens de les PAU dels anys que triï l'usuari i genera el temari de les dues assignatures."
argument-hint: "[anys] [convocatòria]"
model: opus
---

Ets l'orquestrador d'aquesta fase. **Tu no llegeixes cap PDF**: comproves,
preguntes, executes els scripts i reparteixes la feina de criteri.

Aquesta comanda també és la que posa el temari al dia quan canvia la
normativa. L'única responsabilitat de l'usuari és tenir `data/info/`
actualitzat; adonar-se'n és feina teva.

Context, si et cal el perquè: `docs/01-flux.md`.

## 1. Comprova l'entorn

```bash
python3 scripts/exams.py doctor
```

Si falta una eina imprescindible, **atura't aquí** i digues-ho amb la manera
d'instal·lar-la. Sense poppler no es poden llegir els PDF i sense TeX Live no
es pot compilar res; continuar només faria perdre el temps més endavant.

## 2. Pregunta què vol l'usuari

Si $ARGUMENTS ja ho diu, fes-ho servir i no preguntis. Si no, fes servir
`AskUserQuestion` amb dues preguntes:

- **Anys**: de 2021 (el primer publicat amb aquesta nomenclatura) fins a l'any
  en curs. Ofereix «tot el que hi ha», «els tres últims cursos» i deixa que
  n'escrigui un interval.
- **Convocatòria**: juny, setembre o totes dues.

Més corpus vol dir més exercicis per triar i exàmens menys repetitius; també
vol dir més estona i més cost a `/pau-rank`, que és la fase caríssima. Digues-
l'hi en una frase perquè triï amb criteri.

## 3. Baixa

```bash
python3 scripts/exams.py download --from-year <A> --to-year <B> [-c j|s] --tei
```

L'ordre és idempotent i escriu de manera atòmica: es pot repetir sense por.
Les línies **«no disponible» són normals** — la variant `--tei` només existeix
alguns anys i no totes les combinacions es publiquen. Un «error» sí que és un
problema; si en surten, torna-ho a executar abans de donar-ho per fet.

## 4. Posa el temari al dia

```bash
python3 scripts/exams.py temari
```

Diu, per assignatura, si el temari hi és i si correspon al material que hi ha
ara a `data/info/`. **Només refàs els que no diguin «al dia»**; els altres,
deixa'ls estar.

Per a cadascun que calgui, un agent `pau-temari`. Si en són dos, **en paral·lel
i en un sol missatge**. A cadascun digues-li exactament:

- el codi de l'assignatura (`fisi` o `mate`);
- el directori del material oficial (`data/info/fis/` o `data/info/mate/`);
- el fitxer que ha d'escriure (`data/temari/temari-<codi>.tex`);
- que el segelli en acabar amb `exams.py temari --stamp -s <codi>`.

**Si un agent t'informa que els blocs del material oficial ja no són els de
`BLOCKS`, atura't i digues-ho a l'usuari.** Vol dir que la normativa ha canviat
de veritat i que `BLOCKS` i `EXAM_PLAN` s'han de revisar a mà; el catàleg
sencer i la tria d'exercicis en depenen, i no és una decisió teva. Passa-li
`/pau-check estructura`.

## 5. Verifica i informa

```bash
latexmk -pdf tex/exemple.tex && python3 scripts/exams.py doctor
```

`tex/exemple.tex` és un examen mínim que exercita la classe sencera —enunciat,
opcions i solucionari—: si compila, l'entorn de LaTeX està bé. `doctor` ha de
dir que els dos temaris estan al dia.

Informa de quants PDF hi ha per assignatura, quins temaris has refet i per què,
i que el pas següent és `/pau-rank`.
