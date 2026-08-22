# El flux

## La idea

El projecte reutilitza exercicis reals de les PAU per muntar exàmens nous. Això
són quatre feines molt diferents, i barrejar-les és el que fa que surti car i
malament:

```
   PDF de les PAU  ──▶  catàleg  ──▶  tria  ──▶  examen
   (data/pdfs/)         (JSON)       (select)   (exams/*.tex)

   /pau-init            /pau-rank    ────────  /pau-create  ────────
   baixar               llegir       triar     transcriure  resoldre
   determinista         criteri      det.      criteri      criteri
```

Cada fase deixa el seu resultat **escrit en disc**, i la següent només llegeix
això. Aquesta és tota l'arquitectura: si una fase s'interromp, es reprèn; si es
torna a executar, no repeteix el que ja hi ha; i cap fase ha de tornar a obrir
els PDF que ja ha llegit una altra.

## Qui fa què

| | Ho fa | Per què |
|---|---|---|
| Baixar el corpus | Python | No hi ha res a decidir. |
| Escriure el temari | Agent | Cal llegir el currículum oficial, que canvia. Detectar que ha canviat, això sí, és Python. |
| Classificar cada exercici | Agent | Cal llegir l'enunciat i entendre de què va. |
| Puntuar-ne la dificultat | Agent | És un judici, i relatiu als altres exercicis del bloc. |
| **Triar els exercicis d'un examen** | **Python** | Estructura oficial, nivell mitjà i no repetir són restriccions, no criteri. |
| Transcriure els enunciats | Agent | Cal llegir la pàgina renderitzada i escriure LaTeX. |
| Escriure les solucions | Agent | Cal seguir la pauta oficial i detectar-ne els errors. |
| Comprovar l'examen | Python | Punts, estructura, figures i compilació són verificables. |

La línia en negreta és la que més diners estalvia. La tria d'exercicis sembla
una feina de criteri i no ho és: `exams.py select` llegeix el catàleg, aplica
`EXAM_PLAN`, descarta el que ja ha sortit i busca la combinació que s'acosta al
nivell demanat. Un model que faci això ha de carregar-se tot el catàleg al cap i
fer aritmètica de mitjanes; costa car i s'equivoca.

## Les quatre fases

### 1. `/pau-init` — el material

Baixa de [selecat.cat](https://selecat.cat/pau) els enunciats i les correccions
dels anys i la convocatòria que digui l'usuari, i genera el temari oficial de
cada assignatura llegint el currículum de `data/info/`.

Idempotent en els dos sentits: els PDF que ja hi són no es tornen a baixar, i
els temaris només es refan si falten o si el material oficial d'on van sortir
ha canviat. Aquesta segona part és el que fa que la comanda serveixi també per
posar el projecte al dia quan canvia la normativa; vegeu
[00-inici-rapid.md](00-inici-rapid.md#quan-canvia-la-normativa).

### 2. `/pau-rank` — el catàleg

Un agent per PDF llegeix l'enunciat, n'aïlla cada exercici, el classifica per
bloc i tema, anota a quines pàgines és i on és la seva correcció, i n'extreu les
figures. Després, un agent per bloc de sabers puntua la dificultat de tots els
exercicis del bloc, d'1 a 10 i relativament entre ells.

És la fase cara. El catàleg existeix perquè no s'hagi de repetir mai.

**El repartiment de la feina no és arbitrari:**

- La classificació es reparteix **per fitxer** perquè cada agent escriu al seu
  JSON i no en toca cap altre: es poden llançar en paral·lel sense xocar.
- La dificultat es reparteix **per bloc** perquè la puntuació és relativa a tot
  el bloc al llarg dels anys. Un agent que només en vegi un tros no pot situar
  res. Mai dos agents sobre el mateix bloc.

### 3 i 4. `/pau-create` — l'examen

`select` tria els exercicis. Un agent transcriu els enunciats amb les seves
figures; després —mai alhora— un altre escriu les solucions seguint la pauta
oficial de cada exercici. Entremig i al final, `check` verifica.

Un cop fet, `/pau-edit` en canvia un exercici sense refer-lo sencer: la tria del
recanvi la fa el mateix `select`, amb les mateixes restriccions.

## Els límits que el sistema es demana a si mateix

Quan una restricció no es pot complir, **el sistema para i pregunta**. No
inventa i no rebaixa els requisits pel seu compte:

- Si demanes un examen difícil i només queden exercicis fàcils, `select` surt
  amb codi 3 i diu quin marge de nivell és realment possible.
- Si per muntar l'examen caldria repetir un exercici que ja ha sortit, també.
  La decisió de repetir és de qui demana l'examen.
- Si un PDF està il·legible o té una estructura desconeguda, l'agent el deixa
  sense catalogar i ho diu, en comptes d'endevinar-lo.

## Repetir-ho tot

Tot el que generen les fases és regenerable, però **no és gratis**: els PDF es
tornen a baixar en un minut i el catàleg no. Res d'això és al repositori, així
que el que hi ha a `data/catalog/` i `data/figures/` de la teva màquina és
l'única còpia; val la pena una còpia de seguretat.

I van **els dos junts**. El catàleg apunta a les figures; si hi és ell i elles
no, `/pau-rank` no farà res —el catàleg ja hi és— i els exàmens no compilaran.
