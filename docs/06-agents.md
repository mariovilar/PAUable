# Els agents

## El repartiment

**L'orquestració viu a les comandes, no en un agent.** Les comandes
`.claude/commands/pau-*.md` les executa la sessió principal, que és la que pot
preguntar a l'usuari i la que té el context de la conversa. Els subagents només
executen feina definida.

Això no és una preferència d'estil: un subagent **no pot preguntar res a
l'usuari**. `/pau-init` ha de demanar els anys i `/pau-create` ha de plantejar
què fer quan els requisits no es poden complir. Si l'orquestrador fos un
subagent, hauria de decidir per l'usuari, i és precisament el que no volem.

| | Model | Unitat de feina | Quan |
|---|---|---|---|
| Les cinc comandes | Opus (sessió principal) | Una fase | Sempre |
| `pau-temari` | Sonnet | Una assignatura | `/pau-init` |
| `pau-classificador` | Sonnet | **Un PDF** | `/pau-rank` |
| `pau-dificultat` | Sonnet | **Un bloc de sabers** | `/pau-rank` |
| `pau-enunciat` | Sonnet | Un examen, o un sol exercici | `/pau-create`, `/pau-edit` |
| `pau-solucions` | Sonnet | Un examen, o un sol exercici | `/pau-create`, `/pau-edit` |
| `pau-revisor` | Sonnet | Una mostra, un examen o una assignatura | `/pau-check` |

Tots els que toquen el corpus comparteixen la skill `pau-corpus`, que és el seu
manual de treball: com llegir els PDF, els codis de bloc, l'esquema del catàleg
i les convencions de la classe de LaTeX. L'excepció és `pau-temari`, que no la
carrega —ni té l'eina `Skill`— perquè no toca ni el catàleg ni els exàmens: el
poc que necessita, com llegir un PDF renderitzant-lo, ho porta escrit.

## Per què aquestes unitats de feina i no unes altres

- **La classificació es reparteix per fitxer** perquè cada agent escriu al seu
  JSON i no en toca cap altre: es poden llançar en paral·lel sense xocar.
- **La dificultat es reparteix per bloc** perquè la puntuació és relativa a tot
  el bloc al llarg dels anys. Un agent que només vegi un tros no pot situar res.
  **Mai dos agents sobre el mateix bloc.**
- **L'enunciat i les solucions van seqüencials**, mai en paral·lel: el segon
  necessita llegir el que ha escrit el primer.

## Les regles que mantenen el cost baix

1. **Res de criteri per al que és determinista.** Triar exercicis, comprovar
   punts, validar el catàleg i detectar repeticions són ordres de Python. Un
   model que faci aquestes feines costa diners i s'equivoca més.
2. **L'orquestrador dona la feina mastegada.** A `pau-enunciat` se li passa un
   JSON amb els identificadors, els PDF, les pàgines i les figures. No ha
   d'obrir el catàleg ni tornar a executar `select`. Buscar dues vegades el
   mateix és pagar-ho dues vegades.
3. **Cap agent repeteix feina ja escrita.** El catàleg és un registre permanent
   i les fases són idempotents: el que ja té fitxer no es torna a fer.
4. **Els executors escriuen a disc i informen curt.** El detall ja és al fitxer;
   tornar-lo a abocar al missatge final és context pagat dues vegades.
5. **Revisar per mostra, no exhaustivament.** `/pau-check rank` agafa sis
   exercicis per bloc. Si en surten errors, val la pena refer el bloc; si no,
   revisar-ho tot no compensa el que costa.
6. **Els executors no poden llançar agents.** Cap té l'eina `Agent`. La
   ramificació la controla només l'orquestrador.

## Per què no hi ha cap agent «general-purpose»

Un agent de propòsit general comença fred: ha de descobrir on són les coses,
com es llegeixen els PDF i quines convencions segueix el projecte, i sovint
acaba fent una feina que ja estava feta. Cada tasca recurrent d'aquest projecte
té un agent amb el seu encàrrec escrit, i la resta són ordres de Python.

### Els forats que queden

Són els llocs on, tal com està muntat ara, faria falta improvisar. Els deixo
escrits perquè es vegin:

**Arreglar la maquetació.** Quan un examen compila però una equació se surt del
marge, no hi ha cap agent que ho arregli: ho fa l'orquestrador de `/pau-create`,
i està escrit a la comanda. És una feina de LaTeX, curta i amb el context ja
carregat; obrir-hi un agent costaria més que fer-la.

**Canviar l'estructura oficial de la prova.** Si les PAU canvien de format una
altra vegada, `BLOCKS` i `EXAM_PLAN` a `config.py` s'editen a mà. És deliberat:
és una decisió sobre què és un examen vàlid, i d'ella en depenen la
classificació de tot el catàleg i la tria d'exercicis. El que sí que és
automàtic és **adonar-se'n**: `doctor` compara `data/info/` amb l'empremta que
`config.py` porta escrita i demana `/pau-check estructura`, que llegeix el
document oficial i informa de les diferències.

El temari, en canvi, es regenera sense que ningú hi decideixi res: `/pau-init`
el torna a escriure amb `pau-temari`. La diferència és que el temari és text
que va a l'examen i no el llegeix cap ordre, mentre que `BLOCKS` i `EXAM_PLAN`
els llegeixen `select` i `check`.

**Corregir un exercici mal catalogat.** Es torna a encarregar aquell PDF a
`pau-classificador` (esborrant-ne abans el JSON) o es corregeix el JSON a mà.
No hi ha un camí intermedi.

## Les convencions es fan complir, no es documenten

**Escriure una convenció a la documentació no la fa complir.** Els primers
exàmens del projecte van sortir amb mitja dotzena de maneres d'escriure la
puntuació al solucionari sense que cap agent hagués desobeït res: la skill deia
què fer, ningú ho comprovava, i cada agent resolia com li semblava els casos que
la skill no cobria.

Quan surti una regla nova d'aquesta mena, va a `exams.py check`, que és el que
veu cada agent abans de donar la feina per bona. La skill l'explica; el
comprovador la imposa.

Les que hi ha ara: encapçalaments del solucionari amb `\solucio` i companyia,
puntuació amb `\pauta` o `\pautacorreccio` segons l'assignatura, procedència a
cada exercici, estructura oficial de la prova, punts que sumen 10, figures que
existeixen —les de l'enunciat i les de la solució—, cap exercici repetit i cap
parell d'exercicis que comparteixi més d'un tema, que és avaluar el mateix dues
vegades. I dues que no són de convenció sinó de forma: cap `\\comanda` amb
barra doble, que compila net i s'imprimeix com a text pla, i cap número imprès
amb punt decimal, que es mira al PDF perquè al `.tex` n'hi ha per tot arreu i
són `\num` i `\SI` els qui els converteixen.

## Afegir un agent

Un fitxer a `.claude/agents/<nom>.md` amb capçalera YAML:

```yaml
---
name: pau-nou
description: "Què fa i quan s'utilitza."
tools: Bash, Read, Write, Glob, Grep, Skill
model: sonnet
---
```

Dues coses que ja han fallat i val la pena no repetir:

- **La `description` va entre cometes** si conté dos punts seguits d'espai. Sense
  cometes, YAML ho interpreta com una clau i l'agent no es carrega.
- **Els tipus d'agent es carreguen en iniciar la sessió.** Si acabes d'afegir-ne
  un, cal reobrir Claude Code perquè el reconegui.
