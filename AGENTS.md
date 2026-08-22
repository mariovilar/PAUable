# Exàmens de batxillerat a partir de les PAU

Aquest projecte genera exàmens de 2n de batxillerat de Física i Matemàtiques
reutilitzant exercicis reals de les PAU: en baixa el corpus, el classifica i el
puntua, i en munta exàmens nous amb enunciats i solucions en LaTeX.

## La documentació

| Document | Què hi trobaràs |
|---|---|
| [docs/00-inici-rapid.md](docs/00-inici-rapid.md) | Requisits, els tres passos i on va cada cosa. **Comença aquí.** |
| [docs/01-flux.md](docs/01-flux.md) | Les quatre fases, qui fa què i per què. |
| [docs/02-comandes.md](docs/02-comandes.md) | `/pau-init`, `/pau-rank`, `/pau-create`, `/pau-edit`, `/pau-check`. |
| [docs/03-scripts.md](docs/03-scripts.md) | La suite de Python, ordre per ordre. |
| [docs/04-cataleg.md](docs/04-cataleg.md) | El corpus, la nomenclatura, l'estructura oficial de la prova i l'esquema del catàleg. |
| [docs/05-latex.md](docs/05-latex.md) | La classe `examen` i els seus paquets. |
| [docs/06-agents.md](docs/06-agents.md) | El repartiment d'agents, la política de models i els forats coneguts. |

## El flux, en quatre línies

```
/pau-init     baixa el corpus i genera el temari a partir de data/info/
/pau-rank     classifica i puntua tots els exercicis  ← la fase cara, un sol cop
/pau-create   munta un examen del nivell que demanis
/pau-edit     canvia un exercici d'un examen que ja existeix
/pau-check    revisa la feina feta, o el codi contra la normativa vigent
```

Si no saps per on vas: `python3 scripts/exams.py doctor`.

## Coses que no s'han de descobrir dues vegades

- **Els PDF es llegeixen renderitzant-los, mai amb `pdftotext`.** A matemàtiques
  les fórmules són imatges i el text pla les perd sense avisar.
- **La classe `exam` suma els punts de la pregunta i els dels apartats.** Un
  `\question[2.5]` amb dos `\part[1.25]` val 5. Vegeu
  [docs/05-latex.md](docs/05-latex.md).
- **Un PDF pot contenir dos exàmens de sèries diferents.** La sèrie es llegeix
  de la portada, sempre.
- **La tria d'exercicis és de `exams.py select`, no d'un agent.** Vegeu
  [docs/01-flux.md](docs/01-flux.md).
- **Quan una restricció no es pot complir, es pregunta a l'usuari.** No
  s'inventa ni es rebaixa el requisit pel propi compte.
- **Del material, només `data/info/` és al repositori.** El corpus, el temari,
  el catàleg, les figures i els exàmens els generen les comandes i no es
  publiquen: els exàmens de les PAU són de la Generalitat.
- **Al solucionari, els punts van amb `\pauta` o `\pautacorreccio`, i els
  encapçalaments amb `\solucio`.** Cap altra forma, i quina de les dues toca
  ho decideix la pauta oficial, que no és igual a física i a mates. Vegeu
  [docs/05-latex.md](docs/05-latex.md).
- **Els exàmens compilen des de l'arrel i des de `exams/`**, i el PDF va sempre
  a `build/` de l'arrel.
- **El tercer exercici de matemàtiques és compost**: 1,5 punts de probabilitat i
  1 d'un altre bloc. Vegeu [docs/04-cataleg.md](docs/04-cataleg.md).
- **Una convenció nova va a `exams.py check`, no només a la documentació.**
  Escriure-la no la fa complir.
- **Els punts van amb coma a tot arreu**, també al total i a la taula de
  qualificacions. Vegeu [docs/05-latex.md](docs/05-latex.md).
- **Qui manté el projecte només ha de tenir `data/info/` al dia.** Cada temari
  generat i el mateix `config.py` porten l'empremta del material oficial d'on
  van sortir; quan deixa de quadrar, `doctor` demana refer el temari
  (`/pau-init`) o revisar l'estructura (`/pau-check estructura`).

## Estil

Documentació, codi i exàmens, **en català**. Els comentaris expliquen per què,
no què, i el que justifica una decisió va als `docs/`, no al codi. Els noms
d'assignatura són sempre els codis `fisi` i `mate`, del catàleg al LaTeX.

El codi és MIT; el material de les PAU no. Vegeu [README.md](README.md).
