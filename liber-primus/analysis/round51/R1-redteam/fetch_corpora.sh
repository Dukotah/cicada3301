#!/bin/bash
# Fetch non-English corpora for t1 into $R1_CORPUS (scratch; not committed). sha256 recorded in corpora_sha256.txt.
D=${R1_CORPUS:-/c/Users/dukot/AppData/Local/Temp/claude/s/464848423963/scratchpad/corp}; mkdir -p $D; cd $D
curl -sL -o nl_havelaar.txt https://www.gutenberg.org/cache/epub/11024/pg11024.txt
for id in 8224 20802 17489 1012 2000 7000 2229; do curl -sL -o g$id.txt https://www.gutenberg.org/cache/epub/$id/pg$id.txt; done
for b in Matthew Mark Luke John Acts; do curl -sL -o gr_$b.xhtml https://raw.githubusercontent.com/biblicalhumanities/Nestle1904/master/xhtml/$b-ap.xhtml; done
for b in Gen Exod; do curl -sL -o he_$b.xml https://raw.githubusercontent.com/openscriptures/morphhb/master/wlc/$b.xml; done
curl -sL -o on_egils.html "https://heimskringla.no/wiki/Egils_saga_Skalla-Gr%C3%ADmssonar"
curl -sL -o on_ynglinga.html "https://heimskringla.no/wiki/Ynglinga_saga"
curl -sL -o on_volsunga.html "https://heimskringla.no/wiki/V%C3%B6lsunga_saga"
