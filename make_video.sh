#!/usr/bin/env bash
# Fabrique la vidéo du jour à partir de story.json, words.json et voix.mp3 (dans ce dossier).
# Usage : ./make_video.sh AAAAMMJJ    -> sortie/mindset24_AAAAMMJJ.mp4 (~20-25 Mo)
set -euo pipefail
D=${1:?date AAAAMMJJ}
cd "$(dirname "$0")"
python3 build_timing.py story.json words.json
python3 audio.py mix.wav
R=$(python3 -c "import json;print({'doc':'render_doc.py','stade':'render_stade.py','ecrivain':'render_ecrivain.py','route':'render_route.py','cite':'render_cite.py','gare':'render_gare.py','vestiaire':'render_vestiaire.py','village':'render_village.py','port':'render_port.py','pluie':'render_pluie.py','rue':'render_rue.py','phare':'render_phare.py','ligne':'render_ligne.py','bd':'render_bd.py','score':'render_score.py','valise':'render_valise.py','banc':'render_banc.py','brassard':'render_brassard.py','3d':'render_3d.py','neige':'render_fable.py','cage':'render_cage.py','essai':'render_essai.py','tete':'render_tete.py','ounahi3d':'render_ounahi3d.py','ounahi3d13':'render_ounahi3d_ep13.py','ounahi13v2':'render_ounahi13v2.py','ounahi13v3':'render_ounahi13v3.py','ounahi13ia':'render_ounahi13ia.py','ounahi13ias':'render_ounahi13ias.py','alger3d':'render_slimani3d.py','mbeumo14':'render_mbeumo14.py','nesyri15':'render_nesyri15.py','awoniyi16':'render_awoniyi16.py','olajuwon17':'render_olajuwon17.py','kipchoge18':'render_kipchoge18.py','blakely19':'render_blakely19.py','honda20':'render_honda20.py','jobs20':'render_jobs20.py','jordan21':'render_jordan21.py','disney22':'render_disney22.py','oprah22':'render_oprah22.py','kane23':'render_kane23.py','sanders23':'render_sanders23.py','kane24':'render_kane24.py','rock25':'render_rock25.py','einstein26':'render_einstein26.py','spielberg27':'render_spielberg27.py','griezmann28':'render_griezmann28.py','sheeran29':'render_sheeran29.py','ford30':'render_ford30.py','edison31':'render_edison31.py','curie32':'render_curie32.py','curie32n':'render_curie32n.py','curie32m':'render_curie32m.py','osimhen33':'render_osimhen33.py','harvey34':'render_harvey34.py','beyonce35':'render_beyonce35.py','lewandowski36':'render_lewandowski36.py','lee37':'render_lee37.py','bolt38':'render_bolt38.py','atkinson39':'render_atkinson39.py','gaga40':'render_gaga40.py','vandijk41':'render_vandijk41.py','curry42':'render_curry42.py','serena43':'render_serena43.py','stallone44':'render_stallone44.py'}.get(json.load(open('timing_voix.json')).get('style'),'render.py'))")
python3 $R timing_voix.json video_brut.mp4 > render.log 2>&1
mkdir -p sortie
ffmpeg -v error -y -i video_brut.mp4 -i mix.wav -map 0:v -map 1:a -c:v libx264 -preset slow -b:v 4.5M -maxrate 6M -bufsize 9M \
  -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart -shortest "sortie/mindset24_${D}.mp4"
ls -la "sortie/mindset24_${D}.mp4"
