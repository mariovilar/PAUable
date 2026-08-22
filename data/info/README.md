# El material oficial de les PAU

Aquest directori és **l'única cosa d'aquest projecte que has de mantenir tu**.
Tot el que se'n deriva —el temari que surt a la portada de cada examen,
l'estructura de la prova, els blocs de sabers, el repartiment de punts— es
llegeix d'aquí.

```
data/info/fis/     Física
data/info/mate/    Matemàtiques
```

Hi van els documents oficials del Departament, en PDF: el **currículum** o
relació de conceptes objecte d'avaluació, l'**estructura de la prova**, els
**criteris d'avaluació** i, si n'hi ha, els exàmens i les correccions d'exemple.
Els noms de fitxer no importen; el contingut, sí.

## Amb quina normativa està fet això ara

| | |
|---|---|
| Currículum | Decret 171/2022 |
| Model de prova | PAU 2025 (documents `pau25_*`, publicats l'octubre del 2024) |
| Vigència | L'estructura segueix sent la vigent al juny del 2026 |

Els exàmens que genera el projecte reprodueixen **aquesta** estructura. Els
exercicis del corpus poden venir d'anys anteriors amb una altra, però se'n
reaprofiten els exercicis, no la manera d'organitzar la prova.

## Quan canviï

Substitueix o afegeix els PDF nous i executa:

```bash
python3 scripts/exams.py doctor
```

El projecte porta escrita una empremta del material amb què es va generar cada
cosa, i les compara amb el que trobi aquí. Segons què hagi canviat, t'anirà a
`/pau-init` —que refà el temari— o a `/pau-check estructura` —que contrasta els
blocs, els punts i l'estructura amb el codi i t'informa del que caldria tocar.

Vegeu [docs/00-inici-rapid.md](../../docs/00-inici-rapid.md#quan-canvia-la-normativa).

## Un avís sobre el corpus antic

Si amplies el corpus cap enrere, tingues present que **un exercici d'un any amb
un altre currículum pot avaluar coses que avui ja no entren**. El projecte no
ho pot saber tot sol: classifica cada exercici en un dels blocs vigents i, si
no hi encaixa, l'agent ho ha de dir en comptes d'encabir-l'hi a la força. Els
exercicis d'abans del currículum actual s'han de mirar amb aquest ull.

## Els drets

Aquests documents són de la Generalitat de Catalunya. Són al repositori perquè
el projecte no funciona sense ells i són de difusió pública; la llicència MIT
del projecte **no els cobreix**. Vegeu la [nota del README](../../README.md#llicència-i-material-de-les-pau).
