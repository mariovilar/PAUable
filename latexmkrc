# SPDX-License-Identifier: MIT
use Cwd qw(abs_path);

# `latexmk' llegeix el fitxer de configuració del directori de treball i no en
# busca cap més amunt, així que «.» tant pot ser l'arrel com exams/. L'arrel es
# reconeix per la classe.
my $project_dir = abs_path('.');
$project_dir = abs_path('..') unless -e "$project_dir/tex/examen.cls";

# Absolut perquè valgui des dels dos directoris; \graphicspath, que és relatiu
# al directori de treball, no.
$ENV{'TEXINPUTS'} = "$project_dir/tex//:$project_dir/data/temari//:"
    . "$project_dir/data/figures//:" . ($ENV{'TEXINPUTS'} // '');

$out_dir = "$project_dir/build";
$aux_dir = "$project_dir/build";
$pdf_mode = 1;
$pdflatex = 'pdflatex -synctex=1 -shell-escape -interaction=nonstopmode %O %S';
$max_repeat = 5;
