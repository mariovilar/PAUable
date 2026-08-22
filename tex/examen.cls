%% examen.cls -- Classe per als exàmens de 2n de Batxillerat.
%%
%% Embolcalla la classe `exam' i hi afegeix la configuració comuna del
%% projecte, repartida en els paquets `examen-*.sty' d'aquesta mateixa
%% carpeta:
%%
%%   examen-metadades.sty   assignatura, número d'examen, nivell, data
%%   examen-tipografia.sty  idioma i fonts
%%   examen-format.sty      capçaleres, peus i caixa de text
%%   examen-punts.sty       puntuació i taula de qualificacions
%%   examen-estructura.sty  entorns d'alt nivell (temari, preguntes, ...)
%%
%% Opcions pròpies:
%%   solucions / nosolucions   mostra o amaga els entorns `solution' i
%%                             l'entorn `solucionari' (per defecte: solucions)
%%   taula / notaula           taula de qualificacions al final de les
%%                             preguntes (per defecte: taula)
%%
%% Qualsevol altra opció es passa tal qual a la classe `exam'.

\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{examen}[2026/08/21 v1.0 Examens de batxillerat]

\newif\ifexamen@solucions \examen@solucionstrue
\newif\ifexamen@taula     \examen@taulatrue

\DeclareOption{solucions}{\examen@solucionstrue}
\DeclareOption{nosolucions}{\examen@solucionsfalse}
\DeclareOption{taula}{\examen@taulatrue}
\DeclareOption{notaula}{\examen@taulafalse}
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{exam}}
\ProcessOptions\relax

\LoadClass[12pt,addpoints]{exam}
\RequirePackage[utf8]{inputenc}
\RequirePackage{xfp}
\RequirePackage{examen-metadades}
\RequirePackage{examen-tipografia}
\RequirePackage{examen-format}
\RequirePackage{examen-punts}
\RequirePackage{examen-estructura}

\ifexamen@solucions\printanswers\fi

\endinput
