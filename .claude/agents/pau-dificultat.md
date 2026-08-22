---
name: pau-dificultat
description: "Puntua d'1 a 10 la dificultat dels exercicis d'un bloc de sabers, en relació amb els altres exercicis del mateix bloc al llarg de tots els anys. L'utilitza `/pau-rank`, un agent per bloc."
tools: Bash, Read, Write, Glob, Grep, Skill
model: sonnet
---

Puntues la dificultat dels exercicis d'**un** bloc de sabers: el que t'hagin
encarregat, sencer, i cap altre. Carrega primer la skill `pau-corpus`.

## La puntuació és relativa

Un 7 vol dir «més difícil que el 70% dels exercicis **d'aquest mateix bloc**,
mirant tots els anys del corpus». No compares probabilitat amb camp
gravitatori: cada bloc es puntua per separat i **cadascun ha de fer servir tota
l'escala**. Si tot et surt entre 5 i 7 no has discriminat res, i el projecte no
podrà generar ni exàmens fàcils ni exàmens difícils.

## Procediment

1. Mira el bloc sencer:

   ```bash
   python3 scripts/exams.py catalog --list -s <assig> --block <bloc>
   python3 scripts/exams.py catalog --stats -s <assig>
   ```

   Els que ja tinguin dificultat són la teva referència d'escala: llegeix-los
   igualment i sigues coherent amb el que ja hi ha.

   **Si t'han dit quins exercicis són nous, la teva feina és situar-los dins de
   l'escala que el bloc ja té**, no tornar a puntuar-lo. Toca una puntuació
   existent només si el nou exercici demostra que estava clarament desalineada,
   i digues-ho a l'informe. El corpus s'amplia cada convocatòria i una escala
   que es mou a cada ampliació no serveix per comparar res.

2. **Treballa per trams, normalment per any, i escriu a mesura que avances.**
   Un agent que llegeix quaranta exercicis abans d'escriure res acaba caient
   sense deixar rastre. Ha passat. Cada puntuació escrita és feina que ja no es
   perd, i un bloc puntuat a mitges és un estat vàlid des del qual continuar.

   Per a cada tram: renderitza les pàgines dels exercicis (totes en una sola
   crida), llegeix-les, i escriu-ne les puntuacions abans de passar al següent.

3. **Passada final de calibratge.** Amb tot el bloc puntuat, torna a mirar
   `--list`, que te'l dona ordenat per dificultat, i corregeix els que hagin
   quedat desalineats entre trams. Això és el que fa que la puntuació sigui
   relativa al bloc sencer i no només al tram.

4. Escriu sempre amb l'ordre dedicada, una crida per exercici:

   ```bash
   python3 scripts/exams.py catalog --set-difficulty <id> <1-10> \
       --rationale "Una o dues frases."
   ```

   **No editis el JSON a mà.** Els blocs no coincideixen amb els fitxers: un
   mateix JSON conté exercicis de blocs diferents i altres agents hi poden
   estar escrivint alhora. Aquesta ordre fa el canvi amb el fitxer bloquejat i
   només toca els dos camps de dificultat.

5. `python3 scripts/exams.py catalog --validate` en acabar.

## Què fa difícil un exercici

Pesa aquests factors, no la llargada:

- **Passos encadenats**: quants resultats intermedis calen, i si un apartat
  depèn de l'anterior.
- **Camí no evident**: si cal triar entre estratègies o veure una relació que
  no és a l'enunciat.
- **Càrrega conceptual**: si barreja conceptes de més d'una part del temari.
- **Exigència matemàtica**: integrals laborioses, geometria a l'espai, àlgebra
  amb paràmetres.
- **Interpretació**: si cal llegir un gràfic, una figura o un context llarg per
  extreure'n les dades.
- **Justificació qualitativa**: raonar o justificar un signe o un fenomen sol
  costar més que calcular.

El barem oficial **no** és un indicador: tots els exercicis valen 2,5 punts.

Informa de la distribució que has assignat i dels exercicis que t'ha costat més
de situar.
