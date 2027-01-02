# Pipeline quotidien Mindset 24 — mode d'emploi pour la tâche planifiée

Style validé : hologramme blanc (corps anatomique maillé + squelette visible, étoiles qui jaillissent,
sol quadrillé blanc), voix ElevenLabs « Sid » (voice_id V8kvppYJoYqSL61Tr8Dn, modèle eleven_v4),
texte agressif, question finale qui pousse à commenter, slogan « Mindset 24. Change ton mental. Change ta vie. »,
logo MINDSET 24 doré. Vidéo publiée à 20h30 (Africa/Conakry) sur TikTok @mindset24officiel via Metricool (blogId 7642566).

## Structure fixe en 11 temps (une scène 3D par temps — garder cet ordre)
1. stairs   : accroche « Le plus grand mensonge sur … » ([chuckles] au début)      rôle hook = mot choc
2. dice     : la fausse croyance (chance, talent, moment parfait…)
3. chair    : « Réveille-toi » + quelqu'un qui reste assis / attend
4. room     : « Regarde … autour de toi » (enfermement)
5. words    : 3 ennemis -> 3 MOTS 3D qui tombent (words3d, 1 mot court chacun, ≤ 9 lettres idéalement)
6. build    : « c'est toi qui les as construits … brique par brique »          build_start, build_end
7. explode  : ordre de détruire, crié ([shouting])                              boom = le mot crié
8. gates    : une action par jour / un mur à la fois / sans excuse              gate1, gate2
9. sunrise  : la percée (« Et un matin… … ton potentiel »)                      sunrise, arms_up
10. question: [intense] question en commentaire + menace d'abandon             q_line1, q_line2, q_cta, q_end
11. logo    : [serious] Mindset 24. Change ton mental. Change ta vie.           brand, slogan1, slogan2
Durée visée : 61–75 s (PLUS d'1 minute : seules ces vidéos comptent pour le Programme de récompenses des créateurs TikTok ; accroche forte dans les 3 premières secondes pour garder la rétention). Si la voix fait < 61 s, ajouter une phrase à l'histoire plutôt que ralentir. Changer CHAQUE JOUR le sujet (voir HISTORIQUE.md pour ne pas répéter),
les 3 mots, la question et la légende. Niche : réveiller son potentiel, identifier ce qui bloque,
prendre ses responsabilités, confiance, discipline. Ne jamais mentionner de vente du PDF.

## FILM DU DIMANCHE (décision utilisateur du 12/11/2026) — remplace le récap / l'histoire vraie du dimanche
- Chaque DIMANCHE = un épisode d'un FILM DE FOOT IMAGINAIRE en série (61–75 s), même heure 20h30, TikTok + Instagram (file chronologique).
- Héros ORIGINAL « KAÏ » (nom provisoire, à valider) d'un PAYS IMAGINAIRE (« Kalonia », provisoire) pour que chaque spectateur s'y reconnaisse ;
  il vit tout ce que racontent nos vraies histoires (trop petit, recalé à un essai, commence tard, banc, blessure, exil, chômage, penalty raté…).
- Style demandé d'après une vidéo d'exemple de l'utilisateur (compte fitness, NE PAS copier son personnage aux cheveux verts) : fond bleu nuit uni,
  personnage dessiné au trait (peau blanc cassé, contour sombre), cartes arrondies grises, icônes (chrono, vignettes numérotées, VS). Couleur signature : ORANGE/OR.
  Prototype : film/film_style.py + film/film_base.py (planches de test style_1..4 envoyées le 12/11).
- Toujours écrire « Histoire imaginaire » à l'écran et dans la légende (honnêteté : ce n'est pas une vraie histoire). Mêmes règles CONFORMITE.md (aucun nom réel, club, marque).
- Structure : « KAÏ — ÉPISODE N » + « Précédemment… » (2–3 s) + histoire + cri + « Abonne-toi : la suite dimanche prochain » + question sur 10 + slogan.
- Validé par l'utilisateur (12/11) : nom KAÏ, pays imaginaire Kalonia. Rendu voulu = vrai dessin animé / anime (comme sa vidéo d'exemple) -> clips générés par l'UTILISATEUR sur Vidu (gratuit, 540p ; je ne peux pas piloter Vidu depuis une session cloud), puis montage par Claude (voix Sid, sous-titres, musique, titres, CTA, question, logo) et case « Contenu généré par IA » COCHÉE pour le film.
- Kit Vidu de l'épisode 1 (réglages, prompts personnages, 10 plans, voix brouillon) : Claude Docs https://claude.ai/artifact/Gr7uaU6QDS5booXaXDa7zL
- Design de Kaï (12/11) : peau brun foncé, cheveux noirs en petites twists, BANDEAU ORANGE, maillot blanc à col et bandes orange, short bleu marine, crampons noir/orange. (1re version cheveux orange en pointes abandonnée : trop proche d'un héros d'anime connu « petit aux cheveux orange ».) Images de référence Canva : MAHavrWZ_BY (face), MAHavj2Dzsw (profil/dos), MAHavhD8fk8 (visage).

## Calendrier hebdomadaire (décision utilisateur du 31/10/2026)
- Lundi -> samedi : une NOUVELLE vraie histoire (format qui marche : un seul personnage, accroche = un jugement qu'on a tous reçu, décor concret, question chiffrée « sur 10 »).
- DIMANCHE : vidéo RÉCAPITULATIVE de la semaine, ton SÉRIEUX et argumenté : « quelles leçons tirer de ces personnes qui se sont relevées ».
  • Reprendre UNIQUEMENT les faits déjà vérifiés dans HISTORIQUE.md (aucun fait nouveau non vérifié, aucune citation).
  • ATTENTION enseignement 7 (compilation du 26/10 = 277 vues, 0 comm.) : ce n'est PAS une liste de célébrités. C'est UN fil : une accroche universelle,
    puis chaque histoire en 1 flash = 1 LEÇON en un mot (ex. TROP TARD ? / REFUSÉ / TROP LOIN / TROP FRÊLE / RECALÉ), puis la règle commune
    qui s'adresse au spectateur (« personne ne croyait en eux au départ… ils ont refusé d'arrêter »).
  • Décor propre au dimanche, différent des histoires (ex. tableau noir de vestiaire / salle tactique où les 5 leçons s'écrivent à la craie).
  • Question en un chiffre : « Laquelle de ces leçons tu appliques dès demain ? Écris son numéro » ou une note sur 10 ; 61–75 s ; mêmes règles de conformité
    (noms dits à l'oral seulement, jamais à l'écran ni en hashtag).
  • 1er récap : dimanche 01/11/2026 = Drogba (27/10), Stephen King (28/10), Salah (29/10), Mahrez (30/10), Guirassy (31/10).

## Commentaire « à épingler » (01/11/2026)
L'utilisateur n'a PAS l'option « Épingler » sur TikTok (fonction retirée pour beaucoup de comptes depuis 2022). Ne plus dire « épingle-le » :
proposer un « 1er commentaire à poster juste après la publication » (il apparaît en haut comme commentaire du créateur), et mettre l'appel à l'action important DANS la légende.

## Vote du public (décision utilisateur du 01/11/2026)
Le récap du dimanche 01/11 a ouvert un vote : « quelle légende tu veux que je raconte ? » (TOUTES catégories : sport, business, musique, science…).
Les histoires suivantes reprennent les noms les plus demandés en commentaire (capture de l'utilisateur si fournie ; sinon Claude choisit lui-même la légende la plus connue).
Toujours appliquer CONFORMITE.md : personne non controversée, faits vérifiés par recherche web, pas de politicien ; sinon prendre le nom suivant.
Dans la vidéo, dire que c'est une demande du public (« Vous l'avez demandé… »).

## Objectif n°1 : gagner des FOLLOWERS (chaque vidéo doit donner une raison de s'abonner)
- SÉRIE RECONNAISSABLE : chaque vraie histoire est un épisode d'une série au nom fixe, ex. « ILS ONT FAILLI ABANDONNER — Épisode N »
  (titre à l'écran dans les 2 premières secondes + dans la légende). Une série donne envie de suivre la suite.
- CTA D'ABONNEMENT parlé ET écrit, juste avant la question finale, au moment le plus fort de l'histoire, par exemple :
  « Abonne-toi : demain, une autre histoire que personne ne te raconte. » (varier la formule, rester naturel, jamais « follow for follow »).
- ANNONCE DE DEMAIN : finir en teasant l'épisode suivant (« Demain : le joueur que son club a viré à 18 ans… ») -> raison concrète de s'abonner.
- Accroche des 3 premières secondes : une phrase choc + un fait surprenant (pas de logo ni d'intro lente).
- Garder la question simple en commentaire (les commentaires poussent la vidéo vers de nouvelles personnes).
- Légende : 1 phrase choc + « Abonne-toi pour l'épisode de demain » + hashtags de la liste blanche.
- Compteur de la série : Épisode 1 = Giannis Antetokounmpo (04/11) ; Épisode 2 ANNONCÉ dans la vidéo du 04/11 = « le joueur que les grands clubs trouvaient trop petit » = N'Golo Kanté (story_2026-11-03_port.json déjà vérifiée, à refaire avec le personnage « athlète », un nouveau tournant et le format série) -> à faire le 05/11 si la vidéo du 04/11 est publiée telle quelle.
- Épisode 2 = N'Golo Kanté (05/11, style « phare »). Épisode 3 ANNONCÉ dans la vidéo du 05/11 = « le gardien qui était au chômage à 22 ans » = Édouard Mendy (faits vérifiés le 05/11 : sans club après Cherbourg en 2014, inscrit au chômage à 22 ans, 4e gardien/réserve à Marseille 2015, Reims 2016 (titre de 2e div. 2018), Rennes 2019, Chelsea 2020, plus grande coupe d'Europe 2021 (clean sheet en finale), meilleur gardien FIFA + UEFA 2021, Coupe d'Afrique 2022 avec le Sénégal + meilleur gardien du tournoi) -> à faire le 06/11 si la vidéo du 05/11 est publiée telle quelle.
- Épisode 3 = Édouard Mendy (06/11, style « bd »). Épisode 4 ANNONCÉ dans la vidéo du 06/11 = « le joueur qui jouait dans un club de quartier quand les autres étaient déjà en centre de formation » = Ademola Lookman (Nigeria ; club amateur/non-league de quartier (Waterloo FC) jusqu'à ~16 ans, hors des centres de formation, Charlton à 16 ans ; triplé en finale de la 2e coupe d'Europe 2024 ; Ballon d'or africain 2024 — À RE-VÉRIFIER le 07/11 par recherche web ; doute à surveiller : bras de fer avec son club pour un transfert en 2025 (ne pas l'évoquer). Si un doute sérieux apparaît, choisir un autre joueur au parcours « club de quartier -> pro » vérifié et le dire à l'utilisateur) -> à faire le 07/11 (samedi) si la vidéo du 06/11 est publiée telle quelle. Dimanche 08/11 = récap (ou nouvel épisode : voir enseignement 18).
- Épisode 4 = Ademola Lookman (07/11, style « score »). Épisode 5 ANNONCÉ dans la vidéo du 07/11 = « le Guinéen recalé par un club français… qui a fini chez un géant anglais » = Naby Keïta (Guinée ; recalé à un essai à Lorient, Istres en 2e div. française 2013, Salzbourg, Leipzig, Liverpool 2018 — À RE-VÉRIFIER le 08/11 par recherche web ; doutes à surveiller : refus de déplacement et suspension au Werder Brême (2024), blessures à répétition — ne pas les évoquer ; si un doute sérieux apparaît, prendre un autre joueur GUINÉEN au parcours « recalé -> grand club » vérifié et le dire à l'utilisateur) -> à faire le 08/11 (dimanche : nouvel épisode plutôt que récap, enseignement 18) si la vidéo du 07/11 est publiée telle quelle.
- Épisode 5 = Naby Keïta (08/11, style « valise »). Épisode 6 ANNONCÉ dans la vidéo du 08/11 = « le gardien que son grand club n'a jamais fait jouer… et qui a arrêté l'Espagne en Coupe du monde » = Yassine Bounou (Maroc ; faits vérifiés le 08/11 via Wikipédia/wikiwand : né à Montréal 1991, grandit à Casablanca, Wydad dès 8 ans ; recruté à 17 ans par un club français mais « problèmes administratifs » -> n'y joue jamais ; Atlético Madrid 2012 : réserve en 3e div., 3e gardien, AUCUN match de championnat ; prêté à Saragosse en 2e div. 2014–2016 ; Girona 2016 (titulaire en 2018-19) ; Séville 2019 : 2e coupe d'Europe 2020 (penalty arrêté en quart, arrêt décisif en finale) et 2023 (2 tirs au but arrêtés en finale), meilleur gardien de Liga 2021-22 ; Coupe du monde 2022 : 2 tirs au but arrêtés contre l'Espagne en 8e, 1re équipe africaine en demi-finale, 4 clean sheets (record du tournoi) ; Al-Hilal 2023. Doute mineur : refus de parler à la presse en français/anglais à la CAN 2021 (non évoqué). À RE-VÉRIFIER le 09/11) -> à faire le 09/11 si la vidéo du 08/11 est publiée telle quelle.
- Épisode 6 = Yassine Bounou (09/11, style « banc »). Épisode 7 ANNONCÉ dans la vidéo du 09/11 = « le défenseur renvoyé à 15 ans parce qu'il était trop timide… et qui est devenu capitaine de son pays » = Kalidou Koulibaly (Sénégal ; né à Saint-Dié-des-Vosges 1991, club local SR Saint-Dié ; centre de formation de Metz, renvoyé à 15 ans (« trop introverti », sous les attentes du club) ; rappelé par Metz ~3 ans plus tard, 1er contrat pro 2010-11 ; Genk 2012 (coupe de Belgique 2013) ; Naples 2014 ; Chelsea 2022 ; capitaine du Sénégal vainqueur de la Coupe d'Afrique (édition 2021 jouée en 2022) — source worldfootballindex.com 09/11 ; À RE-VÉRIFIER le 10/11 par recherche web (âge exact du renvoi, retour à Metz, capitanat CAN). Doutes à ne pas évoquer : insultes racistes subies (victime), polémiques éventuelles récentes. Si doute sérieux : choisir un autre défenseur africain au parcours « renvoyé -> capitaine » vérifié et le dire à l'utilisateur) -> à faire le 10/11 si la vidéo du 09/11 est publiée telle quelle.
- Épisode 7 = Kalidou Koulibaly (10/11, style « brassard » ; faits re-vérifiés le 10/11 sur Wikipédia EN + worldfootballindex : né à Saint-Dié 1991, parents sénégalais ; Metz 2003 (12 ans), renvoyé à 15 ans « trop introverti, niveau un peu en dessous de nos attentes » (Denis Schaeffer) ; Saint-Dié 2006–2009 ; Metz revient le chercher 2009 ; 1er contrat pro 2010-11, débute à 19 ans ; Genk : coupe de Belgique 2013 ; Naples 2014 : 1er meilleur défenseur de Serie A 2018-19, capitaine pour la 1re fois le 16/12/2018 ; capitaine du Sénégal vainqueur de la CAN 2021 (finale 02/2022), marque son tir au but, 1er capitaine sénégalais à soulever la coupe. Non évoqués : insultes racistes subies (victime), CAN 2025 retirée sur tapis vert). Épisode 8 ANNONCÉ dans la vidéo du 10/11 = « le joueur qui était encore gardien de but à 14 ans… et qui est devenu le transfert record d'un grand club anglais » = Nicolas Pépé (Côte d'Ivoire ; faits vérifiés le 10/11 sur Wikipédia EN : né à Mantes-la-Jolie 1995, parents ivoiriens ; gardien à Solitaire Paris Est jusqu'à 14 ans ; Poitiers en CFA 2 (5e div.) 2012-13 ; Angers 2013 à 18 ans ; prêt à Orléans (National) 2015-16 : 7 buts + montée ; Lille 2018-19 : 22 buts + 11 passes, équipe type ; Arsenal 2019 : record du club 72 M£ ; Coupe d'Afrique 2023 gagnée à domicile avec la Côte d'Ivoire ; Villarreal 2024. Doute mineur à ne pas évoquer : carton rouge (coup de tête) 11/2020 ; ne pas dire qu'il a « réussi » à Arsenal — finir sur la CAN 2023. À RE-VÉRIFIER le 11/11) -> à faire le 11/11 si la vidéo du 10/11 est publiée telle quelle.
- Épisode 8 = Nicolas Pépé (11/11, style « cage »). Épisode 9 ANNONCÉ dans la vidéo du 11/11 = « le joueur recalé à quatre essais… qui a fini dans l'un des plus grands clubs d'Angleterre » = Antoine Semenyo (Ghana ; faits vérifiés le 11/11 sur Wikipédia EN : né à Londres 2000 ; essais ratés à Arsenal, Tottenham, Millwall ; recalé par Crystal Palace à 15 ans après 8 semaines d'essai, a failli arrêter ; académie de lycée (South Gloucestershire and Stroud College) ; Bristol City à 17 ans, 1er contrat pro à 18 ans ; prêts Bath City (6e div., non-league), Newport (4e div., passe d'attaquant à ailier), Sunderland (3e div., 0 but) ; Bournemouth 2023 (~10 M£) : 11 buts en 2024-25 ; Manchester City 01/2026 (~64 M£) : coupe de la Ligue + FA Cup, joueur du mois de février 2026 ; international ghanéen (Coupes du monde 2022 et 2026). Doute à ne pas évoquer : blessure au genou (10/2026). À RE-VÉRIFIER le 12/11. Recherche ciblée : « réussir un essai foot ») -> à faire le 12/11 si la vidéo du 11/11 est publiée telle quelle.
- Épisode 9 = Antoine Semenyo (12/11, style « essai » ; faits re-vérifiés le 12/11 sur Wikipédia EN + premierleague.com : né à Londres 2000, origine ghanéenne ; essais ratés à Arsenal, Tottenham, Millwall (Fulham aussi selon premierleague.com) ; recalé par Crystal Palace à 15 ans après 8 semaines d'essai ; pleure dans la voiture de son père et arrête le foot ~1 an ; à 16 ans académie du South Gloucestershire and Stroud College (Swindon) ; Bristol City à 17 ans après 2 semaines d'essai (09/2017), 1er contrat pro à 18 ans ; prêts Bath City (6e div.), Newport (4e div.), Sunderland (3e div., 7 matchs 0 but) ; Bournemouth 01/2023 (~10 M£), 11 buts en 2024-25 ; Manchester City 01/2026 (~64 M£) ; seul but de la finale de la FA Cup 16/05/2026 (1-0) ; non évoqués : blessure au genou (10/2026), carton rouge 2019). Épisode 10 ANNONCÉ dans la vidéo du 12/11 = « le joueur qui jouait encore en 3e division à 21 ans… et qui est devenu le meilleur buteur de l'histoire de son pays » = Olivier Giroud (faits vérifiés le 12/11 sur Wikipédia EN : débuts pros à Grenoble à 19 ans (2006) ; prêté à Istres en 3e div. (National) 2007-08 : 14 buts ; Tours (2e div.) 2008–2010, meilleur buteur de 2e div. 2009-10 (21 buts) ; Montpellier à 23 ans (2010) : champion de France 2012 + meilleur buteur (21 buts) ; Arsenal 2012 ; champion du monde 2018 ; record de buts de l'équipe de France battu le 04/12/2022, 57 buts en 137 sélections. Doutes à NE PAS évoquer : vie privée (2014), cartons rouges, maillot vendu aux enchères pour le Haut-Karabakh (2023, sujet géopolitique). Pas de racines africaines : public froid à surveiller. À RE-VÉRIFIER le 13/11 ; si doute sérieux, choisir un autre joueur au parcours « 3e division -> record » vérifié et le dire à l'utilisateur) -> à faire le 13/11 si la vidéo du 12/11 est publiée telle quelle.
- Épisode 10 = Olivier Giroud (13/11, style « tete » ; faits re-vérifiés le 13/11 sur Wikipédia EN : né à Chambéry 1986, grandit à Froges près de Grenoble ; centre de formation de Grenoble à 13 ans (1999) ; l'entraîneur Mehmed Baždarević le juge pas au niveau de l'élite et le met sur la liste des transferts ; prêté à Istres en National (3e div.) 2007-08 à 21 ans : 14 buts ; Tours (2e div.) : 21 buts en 2009-10, meilleur buteur + meilleur joueur du championnat ; Montpellier (signé à 23 ans, 2010) : champion de France 2012 + meilleur buteur (21 buts) ; Arsenal 2012 ; champion du monde 2018 ; meilleur buteur de l'histoire de l'équipe de France le 04/12/2022 (57 buts) — record BATTU par Mbappé le 16/06/2026 (Boursorama) -> on dit « un record qu'il a gardé plus de trois ans ». Non évoqués : cartons rouges, vie privée (2014), maillot vendu aux enchères (2023, géopolitique)). Épisode 11 ANNONCÉ dans la vidéo du 13/11 = « le joueur reparti sans contrat après un essai dans un grand club anglais… et qui est devenu quatre fois meilleur joueur d'Afrique » = Yaya Touré (Côte d'Ivoire ; ASEC Mimosas, Beveren (Belgique), essai à Arsenal 2003 sans contrat (permis de travail / essai jugé moyen), Metalurh Donetsk, Olympiakos, Monaco, Barcelone, Manchester City ; 4 fois Joueur africain de l'année CAF 2011–2014 ; CAN 2015 — À RE-VÉRIFIER le 14/11 par recherche web ; doutes à surveiller : déclarations de son agent (2018, polémique « anniversaire » 2013), ne pas les évoquer ; si doute sérieux, choisir un autre joueur africain au parcours « essai raté -> sommet » vérifié et le dire à l'utilisateur) -> à faire le 14/11 (samedi) si la vidéo du 13/11 est publiée telle quelle. Dimanche 15/11 = FILM DU DIMANCHE (Kaï), voir plus haut.
- Après la publication, rappeler à l'utilisateur de répondre aux commentaires (idéalement en vidéo-réponse pour les meilleurs).

## Conformité TikTok
Lire et appliquer CONFORMITE.md à chaque vidéo (sujet, texte, légende, hashtags) — compte monétisé.

## Étapes
1. `git clone --depth 1 -b mindset24-pipeline https://github.com/thas-dv/credistock_gn pipeline` (demander l'accès push
   avec l'outil add_repo owner=thas-dv repo=credistock_gn access=push).
2. Écrire `story.json` (copier la structure de l'exemple : voice_prompt, caption, pinned_comment, scenes[].at,
   roles, words3d, q_pulses, punches, keywords, question{lines, highlight, cta}). Les `at`/rôles désignent
   un mot prononcé ([mot, n-ième occurrence]) — utiliser des mots qui apparaissent exactement dans le texte.
3. Voix : creative_generate_speech (voice_id Sid, eleven_v4, prompt = voice_prompt). Choisir la meilleure prise,
   la télécharger en `voix.mp3`.
4. Horodatage : creative_add_flow_asset_node (generation_id de la prise, même flow) puis creative_transcribe_audio
   (eleven_scribe_v1) ; télécharger `words_download_url` en `words.json`.
5. `./make_video.sh AAAAMMJJ` (~10–15 min) puis contrôler quelques images (ffmpeg -ss … -frames:v 1).
6. ENVOYER la vidéo à l'utilisateur (SendUserFile) + message (SendUserMessage) : thème, texte, légende,
   commentaire à épingler, et demander « publie » ou des corrections. NE RIEN PROGRAMMER AVANT SON ACCORD.
7. Corrections demandées -> modifier story/voix/rendu, renvoyer, redemander.
8. Accord reçu -> pousser la vidéo sur la branche `mindset24-videos` (fichier mindset24_AAAAMMJJ.mp4) ;
   lien public : https://raw.githubusercontent.com/thas-dv/credistock_gn/mindset24-videos/mindset24_AAAAMMJJ.mp4
   -> Metricool createScheduledPost (blogId 7642566, provider tiktok, autoPublish true, date du jour 20:30
   Africa/Conakry, tiktokData.title = légende, isAigc FALSE — ne pas cocher « Contenu généré par IA », demandé par l utilisateur —, privacyOption PUBLIC_TO_EVERYONE).
   Si 20h30 est déjà passé, demander à l'utilisateur l'heure voulue.
9. Ajouter une ligne à HISTORIQUE.md (branche mindset24-pipeline) et pousser.

## Styles visuels (champ "style" de story.json)
- "holo" (défaut, scenes.py + render.py) : hologramme blanc — utilisé le 25/10. Jugé trop répétitif par l'utilisateur.
- "city" (scenes_city.py) : ville néon de nuit bleu/rouge, mannequin blanc. Types : skyline loading busstop eye neon chains snap lasers dawn phoneq logo.
- "doc" (render_doc.py, 2D) : dossiers/archives, tampons rouges, or, grain — VALIDÉ le 26/10 (exemple : story_2026-10-26_doc.json).
  Types : hook musk ma mane stamps graph slam wins you question logo ; "marks" = temps de mots nommés utilisés par les scènes.
  Les scènes musk/ma/mane sont propres à cette histoire : pour un autre sujet, écrire de nouvelles fonctions de scène.
Retour utilisateur (26/10) : changer d'ENVIRONNEMENT et d'ANGLE à chaque vidéo (ne pas refaire la même ambiance que la veille) ;
il aime les EXEMPLES CONCRETS de vraies personnes qui ont échoué puis réussi, pour que le spectateur se reconnaisse dans la situation.
Vérifier les faits sur les personnes réelles avant d'écrire le texte.
- "stade" (render_stade.py, 2D) : stade de nuit, joueur n°11 en silhouette (maillot orange), orange/blanc/vert — VALIDÉ le 27/10
  (exemple : story_2026-10-27_stade.json, histoire de Didier Drogba — ATTENTION : ses hashtags avec nom propre (#drogba) sont INTERDITS, voir CONFORMITE.md). Types : hook exil lemans stamps slam rise chelsea final you question logo.
  Les scènes exil/lemans/rise/chelsea/final sont propres à cette histoire : pour un autre sportif, écrire de nouvelles fonctions de scène.
Retour utilisateur (27/10) : raconter une VRAIE histoire d'une célébrité très connue, du début à la fin (situation bloquée -> refus d'abandonner -> réussite),
et CHANGER DE PERSONNAGE à chaque vidéo (le mannequin hologramme a été jugé trop répétitif).
- "ecrivain" (render_ecrivain.py, 2D) : bureau de caravane la nuit, lampe ambrée, machine à écrire, lettres de refus, écrivain en silhouette générique — 28/10
  (exemple : story_2026-10-28_ecrivain.json, histoire de Stephen King). Types : hook letters nail trailer stamps trash slam deal books you question logo.
  Les scènes letters/nail/trailer/trash/deal/books sont propres à cette histoire.
- "route" (render_route.py, 2D) : route de nuit dans le désert (étoiles, dunes, palmiers) qui passe à l'aube orange, bus, banc, joueur en silhouette
  générique (maillot rouge, sans numéro) — 29/10 (exemple : story_2026-10-29_route.json, histoire de Mohamed Salah ; aucun club nommé, ni à l'écran ni dans le texte).
  Types : hook village bus bench loan stamps slam rise record trophy legend you question logo (scènes propres à cette histoire sauf stamps/slam/you/question/logo).
- "cite" (render_cite.py, 2D) : quartier d'immeubles la nuit (fenêtres allumées), city-stade en béton grillagé, lampadaires sodium -> projecteurs blancs,
  accents cyan/or, joueur en silhouette générique (maillot bleu, sans numéro), recruteurs en silhouette, pyramide des divisions — 30/10
  (exemple : story_2026-10-30_cite.json, histoire de Riyad Mahrez). Types : hook cite frail quimper havre stamps slam england champion award giant you question logo.
- "vestiaire" (render_vestiaire.py, 2D) : RÉCAP DU DIMANCHE — vestiaire la nuit, grand tableau noir tactique (leçons écrites à la craie), casiers génériques, banc,
  silhouette générique — 01/11 (exemple : story_2026-11-01_vestiaire.json). Types : hook board l1 l2 l3 l4 l5 recap slam you question logo (l1–l5 = une leçon par histoire de la semaine, à réécrire chaque dimanche).
Voix sans crédits ElevenLabs : si le compte ElevenLabs est à court, générer la voix Sid via Speko audio_synthesize
(voice V8kvppYJoYqSL61Tr8Dn, model eleven_v4, allowedProviders elevenlabs ; le modèle servi peut être eleven_v3_conversational),
puis transcrire avec Speko audio_transcribe (word_timestamps true, language fr) et corriger le texte des mots (chiffres écrits en lettres) dans words.json.
- "village" (render_village.py, 2D) : village de brousse au crépuscule (terre rouge, baobab, cases au toit de paille, buts de fortune) -> aube dorée ; passage nuit froide/neige pour l'Europe ;
  joueur en silhouette générique (maillot blanc, sans numéro) — 02/11 (exemple : story_2026-11-02_village.json, histoire de Sadio Mané).
  Types : hook village essai regard choix metz stamps slam record sommet afrique ecole you question logo. Pas d'emblème Croix-Rouge (protégé) : hôpital = « H ».
- "port" (render_port.py, 2D) : port de pêche la nuit (phare au faisceau tournant, bateaux, jetée, quai de pierre), toise de mesure, trottinette, joueur en silhouette générique (maillot bleu, sans numéro) -> aube dorée — 03/11 (exemple : story_2026-11-03_port.json, histoire de N'Golo Kanté).
  Types : hook paris amateur port debut stamps slam montee angleterre monde regard you question logo. Attention : le make_video.sh peut dépasser 10 min -> lancer le rendu en arrière-plan (nohup) et attendre le fichier.
- "pluie" (render_pluie.py, 2D) : terrain de foot la nuit sous la pluie (projecteurs, but, point de penalty, flaques, immeubles au loin) -> la pluie s'arrête, aube dorée ; joueur générique maillot vert sans numéro, gardien générique jaune — 03/11 v2 (exemple : story_2026-11-03_pluie.json, histoire de Kylian Mbappé, demandée par l'utilisateur à la place de Hakimi, refusé car procès en cours).
  Types : hook bondy monaco mondial euro stamps slam finale reve regard you question logo.

- "rue" (render_rue.py, 2D) : rue d'immeubles blancs la nuit (balcons, lampadaires), grillage, terrain de basket en plein air (panier) -> projecteurs de salle, aube dorée ; personnage « athlète » maillot violet sans numéro — 04/11 (exemple : story_2026-11-04_rue.json, histoire de Giannis Antetokounmpo, basket).
  Types : hook athenes rue baskets salle draft pivot progres finale regard you question logo. Tournant crié : « LE MONDE VA APPRENDRE SON NOM ! » (projecteurs qui s'allument + dunk). Scène « abonne » (bouton ABONNE-TOI + DEMAIN · ÉPISODE N + teasing) et bandeau de série (series_banner, 0–3 s) réutilisables.

- "phare" (render_phare.py, 2D) : port de pêche la nuit (décor de render_port.py) + personnage « athlète » (maillot sarcelle sans numéro) + bandeau de série + scène abonne — 05/11 (exemple : story_2026-11-05_phare.json, Kanté épisode 2).
  Types : hook paris amateur port debut mesure course montee angleterre monde regard you abonne question logo. Tournant crié « TROP PETIT ? ALORS IL VA COURIR POUR DEUX ! » (scène course : phare + sprint + double).
  Le boom doit tomber dans la 7e scène (audio.py aligne les scènes par position : 6e = build, 7e = explode).

- "ligne" (render_ligne.py, 2D) : LA LIGNE DE CARRIÈRE — ligne dorée façon plan de métro sur plan quadrillé bleu nuit, une carte par étape (âge/année/fait),
  plongée rouge à la relégation, ligne DÉDOUBLÉE au tournant crié, dézoom final sur tout le parcours — 05/11 v2 (exemple : story_2026-11-05_ligne.json).
  Étapes définies dans la liste ST (positions monde, temps = marks) : à réécrire pour chaque histoire. AUCUN personnage.

## Retour utilisateur du 05/11/2026 (IMPORTANT)
- « Toujours la même façon de manipuler le ballon… il faut changer l'animation » : le joueur dessiné qui jongle/court revenait dans toutes les vidéos.
  -> Changer de PRÉSENTATION (pas seulement de décor) : 05/11 = « ligne de carrière » sans personnage. Prochaines idées à alterner : bande dessinée
  (cases qui claquent), typographie cinétique pure (mots/chiffres géants), dossier de recruteur / fiche de scouting, carte avec trajet, compteur/tableau de score.
  Ne pas réutiliser le même format deux jours de suite.

## Retour utilisateur du 03/11/2026 (IMPORTANT)
- Le personnage « silhouette bâton » revenait dans toutes les vidéos : NE PLUS L'UTILISER. Utiliser le personnage « athlète » détaillé (athlete_personnage.py,
  déjà intégré dans render_pluie.py : membres effilés, maillot ombré, short, chaussettes, crampons, cheveux, sans visage) ou un autre personnage bien dessiné, et le faire évoluer.
- Le moment « mots tamponnés (X / Y / Z) + Il aurait pu… [shouting] IL A CONTINUÉ ! » revenait trop souvent : CHANGER le tournant à chaque vidéo
  (ex. 03/11 : « Les critiques pleuvent. Ce soir-là, beaucoup pensent qu'il ne s'en relèvera pas. [shouting] ILS SE TROMPENT ! » + éclair, pluie figée dorée).
  Garder un cri [shouting], mais avec d'autres mots et une autre mise en scène.

- "bd" (render_bd.py, 2D) : BANDE DESSINÉE — papier crème tramé, cases à bord noir épais qui CLAQUENT (zoom + rotation), encadrés jaunes de NARRATEUR (jamais de bulle de parole attribuée à une personne réelle), onomatopées dans des éclats (BOUM !, VICTOIRE !), lignes de vitesse au cri — 06/11 (exemple : story_2026-11-06_bd.json, Mendy épisode 3). Aucun personnage animé : objets encrés (téléphone « 0 APPEL », calendrier barré, porte, maillots numérotés, gants, carton rouge, coupes génériques, carte d'Afrique simplifiée sans drapeau).
  Types : hook intro havre cherbourg chomage marseille gants reims europe afrique coupes you abonne question logo (le cri = 7e scène « gants »). Fonctions réutilisables : panel(), caption(), onom(), speed_lines(), glove(), phone(), jersey(), cup(), calendar().
  Voix : quand Speko renvoie > 75 s, raccourcir les pauses > 0,5 s à 0,35 s puis atempo, et recalculer les horodatages (script trim_map : transcription Speko de la prise brute -> temps convertis), car l'envoi d'un fichier vers ElevenLabs (elevenlabsusercontent.com) est bloqué par le proxy.

- "score" (render_score.py, 2D) : TABLEAU D'AFFICHAGE LED de stade — tout l'écran est un panneau à points lumineux (rendu basse résolution 120x214 « LED » -> points + halo), bandeau de série défilant en haut pendant toute la vidéo, compteurs qui défilent (âge, buts, matchs), score de finale, flash au cri — 07/11 (exemple : story_2026-11-07_score.json, Lookman épisode 4). AUCUN personnage.
  Types : hook intro quartier essai debut prets zero italie finale afrique gamin you abonne question logo (cri = 7e scène « zero » : IL REPART DE ZÉRO EN ITALIE !). Fonctions réutilisables : led(), ltext() (ajuste la taille à 100 LED de large), counter(), flash_bar(), ball(), cup(), xmark(), arrow_down(), sparkle(), header().
  Voix trop longue (Speko 96,6 s) : script cutmap.py dans le dossier de travail = coupes explicites (début:fin) + pauses > 0,4 s ramenées à 0,3 s + atempo, et recalcul des horodatages depuis la transcription Speko.

- "valise" (render_valise.py, 2D) : côte de Conakry au crépuscule (océan, lune/soleil, palmiers, maisons aux toits de tôle, latérite) ; passages Europe = teinte froide + bruine (cold()) ; aube dorée ; personnage « athlète » maillot jaune sable sans numéro avec une VALISE (marche, s'assoit dessus, la brandit au cri), avion, portes qui se ferment, ESCALIER de carrière, brassard « C » — 08/11 (exemple : story_2026-11-08_valise.json, Keïta épisode 5).
  Types : hook intro conakry lorient lemans portes valise istres sommet titres regard you abonne question logo (cri = 7e scène « valise » : IL NE RANGE PAS SA VALISE !). Fonctions réutilisables : suitcase(), plane(), door(), cold(), xmark(), tin(), armband(), crowd(), glove(), escalier STEPS.

- "banc" (render_banc.py, 2D) : stade de nuit (tribunes à points, pylônes de projecteurs qui s'allument, pelouse rayée), BANC DE TOUCHE abrité, pluie froide pour l'Europe (cold()), flashback Casablanca (maisons blanches au crépuscule, casa_bg()) ; personnage « athlète » GARDIEN (maillot violet sans numéro, gants blancs via la variable GLOVE) : assis sur le banc, se lève d'un bond au cri, PLONGE (dive()) — 09/11 (exemple : story_2026-11-09_banc.json, Bounou épisode 6).
  Types : hook intro casa france madrid banc heure pret seville mondial regard you abonne question logo (cri = 7e scène « heure » : SON HEURE VA ARRIVER ! + horloge + projecteurs). Fonctions réutilisables : bench(), goal(), gloves(), dive(), clock(), paper(), casa_bg(). Bandeau de série à partir de 0,5 s (l'accroche passe d'abord).
  Voix : ElevenLabs = 52 crédits -> Speko (81 s brut) -> cutmap.py (pauses > 0,4 s -> 0,3 s) ×1,03 = 72,8 s ; transcription Speko (gemini) arrondie à 0,1 s.

- "brassard" (render_brassard.py, 2D) : petite ville de MONTAGNE la nuit (crêtes et sapins sur 3 plans, lune, maisons aux fenêtres allumées), petit terrain de club local avec PALISSADE en bois et un seul lampadaire ; brume qui glisse + crachin pour les passages froids (cold()) ; la lumière monte jusqu'au doré ; personnage « athlète » DÉFENSEUR (maillot corail sans numéro, P() agrandit ×1,25) : tête basse (pose shy), sac de sport qui tombe (bag()), ONDES DE VOIX au cri (waves()), bras écartés (wide), tacle glissé (slide + rot), escalier de carrière, brassard « C » (armband()), tir au but (kick) — 10/11 (exemple : story_2026-11-10_brassard.json, Koulibaly épisode 7).
  Types : hook intro ville metz renvoi retour voix pro naples afrique regard you abonne question logo (cri = 7e scène « voix » : SA VOIX, IL VA LA TROUVER SUR LE TERRAIN !). Fonctions réutilisables : bag(), boots(), waves(), door(), armband(), others(), crowd(up_all), goal(), trophy().
  Voix : ElevenLabs direct = 2 984 crédits estimés (compte vide) -> Speko eleven_v4 (87,7 s brut) -> cutmap.py (pauses > 0,4 s -> 0,3 s) ×1,10 = 75,1 s ; transcription Speko (gemini) corrigée à la main (« contre marque » -> « qu'on te remarque », « tir » -> « tirs »). Attention : « SA » apparaît aussi dans « sa ville » -> at = ["SA", 2].

- "neige" (render_fable.py, fait par Fable le 10/11) : ville de montagne enneigée DE JOUR (toits enneigés, sapins, fumée), personnage en tenue d'hiver (bonnet, veste framboise), traces de pas, buée, grille du centre de formation, pelle, pneu tiré, « mur » défensif, onde circulaire neige -> pelouse au cri (reveal()), stades génériques (make_stadium belg/ital/afr).
- "3d" (render_3d.py = render_fable.py + bloc « MISE EN SCÈNE 3D » à la fin) — STYLE VALIDÉ le 10/11 (retour utilisateur : « il ne se déplace qu'horizontalement, il faut une vraie animation 3D, qu'il se déplace dans tous les sens ») :
  • héros sur sol en PERSPECTIVE : PATH(type, k) -> profondeur ZF (>1 loin, <1 près), décalage DX, saut JMP, marche auto (WALK) ; P()/shadow()/band_on_arm()/trophy() projetés via Q(x, y) ; fixed=True pour les éléments du décor (gardien adverse) ;
  • CAMÉRA : CAMF(type, k) -> zoom, pan x/y, yaw (orbite), pitch (plongée / contre-plongée), roulis + caméra à l'épaule, appliquée au MONDE par homographie dans topsh() (les textes restent nets par-dessus).
  • À FAIRE pour les prochains épisodes : garder ce moteur 3D (copier render_3d.py, réécrire les scènes et PATH/CAMF) ; chaque scène = un déplacement en profondeur ou en diagonale + un mouvement de caméra différent ; jamais de déplacement seulement horizontal.
- SEO (décision utilisateur du 10/11) : utiliser les mots que les gens TAPENT dans la recherche TikTok (Analytique > Recherches effectuées) dans la légende, la voix et l'écran, et pour choisir les sujets (voir enseignement 31 de PERFORMANCES.md).

- "cage" (render_cage.py = moteur 3D de render_3d.py) : terrain synthétique de quartier à Paris sous un MÉTRO AÉRIEN générique (viaduc en fer, rame claire sans logo), immeubles en pierre à balcons, toits en zinc ; modes dusk/night/gold + rue pavée la nuit ; stades génériques amat/fr/eng/afr — 11/11 (exemple : story_2026-11-11_cage.json, Pépé ép. 8). Types : hook intro quartier cages poitiers doute retard angers lille afrique regard you abonne question logo (cri = 7e scène « retard »). Fonctions : make_paris(), train(), glove_sprite(), clock(), speed_lines(), others(), counter(), arrow_up(), rain() ; P(..., gk=True) = tenue de gardien avec gants. make_video.sh connaît maintenant 3d / neige / cage.

- "essai" (render_essai.py = moteur 3D de render_3d.py) : PARKING de centre d'entraînement la nuit sous la pluie (grillage, portail à deux battants gate(k), mâts de projecteurs, flaques), modes night/dusk/gold ; rue de maisons mitoyennes en briques (make_terrace) ; campagne au petit matin dans la brume (make_country fog/gold) ; route de campagne au crépuscule avec panneaux de divisions (make_road + signpost()) ; stades génériques — 12/11 (exemple : story_2026-11-12_essai.json, Semenyo ép. 9). Héros maillot vert sans numéro ; sweat à capuche + jean (P(..., hood=True)). Animations : portail qui se ferme à chaque essai, voiture du père vue de côté avec silhouette tête basse et pluie sur la vitre (car()), calendrier dont les pages s'envolent (calendar()), crampons qui volent jusqu'à lui au cri (boot()), sac de sport (bag()), tableau de score (scoreboard()). Types : hook intro essais palace voiture pause crampons college prets bournemouth finale regard you abonne question logo (cri = 7e scène « crampons » : MAIS UN AN PLUS TARD, IL REMET LES CRAMPONS ! ; révélation parking nuit -> campagne dorée).
  Voix : ElevenLabs « générations gratuites saturées » -> Speko eleven_v4 (81,1 s brut) -> cutmap.py (pauses > 0,4 s -> 0,3 s) ×1,03 = 73,5 s ; transcription Speko (gemini) corrigée (« et c'est raté » -> « essais ratés », « nom » -> « non »).

- "tete" (render_tete.py = moteur 3D de render_3d.py) : petit STADE DE 3e DIVISION du SUD au bord d'un étang (pins parasols pine(), collines, tribune en béton à droite STAND/SEATS, main courante, 2 petits pylônes), modes dusk/night/lit/gold ; village de MONTAGNE (make_alps : chalets en bois, sommets enneigés, sapins, centre de formation générique) — 13/11 (exemple : story_2026-11-13_tete.json, Giroud ép. 10). Héros maillot rouge sans numéro. Animations : frappes contre le mur du chalet, sac sur l'épaule (bag_shoulder()), assis seul la nuit (pose « sit »), MISTRAL (wind()), JEU DE TÊTE complet (header() : centre en cloche, saut, tête, ballon au fond), projecteurs + faisceaux (beams()), tribune qui se REMPLIT et dont les spectateurs TOURNENT LA TÊTE (fans(dens, look, cheer)), mur de 57 ballons (ball_wall()), mot barré (strike()). Types : hook intro village formation pret doute cri buts montpellier monde record regard you abonne question logo (cri = 7e scène « cri » : LUI ? IL VA MARQUER JUSQU'À CE QU'ON LE REGARDE !).
  Voix : ElevenLabs 52 crédits + Speko 402 (ElevenLabs réservé aux comptes rechargés) -> SECOURS Cartesia sonic-3.5 voix « Etienne » (c6ccfe32-6bee-484a-a8a2-7a51bee93f99) via Speko audio_synthesize (constraints.allowedProviders.tts = ["cartesia"]), texte SANS balises [chuckles]/[shouting] et SANS MAJUSCULES au cri (les majuscules font épeler/dérailler la voix), 80,3 s brut -> cutmap.py (pauses > 0,4 s -> 0,3 s) ×1,03 = 72,1 s ; transcription Speko (gemini), cri remis en majuscules dans w2.txt pour les sous-titres.

## Instagram (depuis le 09/11/2026)
RÈGLE UTILISATEUR (11/11/2026) : sur Instagram, TOUJOURS respecter l'ORDRE CHRONOLOGIQUE de publication TikTok (une vidéo plus ancienne passe avant une plus récente). Le 11/11, Mahrez (TikTok 30/10) et Guirassy (TikTok 31/10), oubliées, ont été insérées le 12/11 et le 13/11 (fichiers originaux sans filigrane = media static.metricool.com des posts TikTok, trouvés avec getScheduledPosts sur la date TikTok) et toute la file a été décalée de 2 jours. Les vidéos d'avant le 30/10 (Drogba, King, Salah…) ne sont pas reprises. Nouvelle file : 12/11 Mahrez, 13/11 Guirassy, 14/11 Giannis ép.1, 15/11 Kanté ép.2, 16/11 Mendy ép.3, 17/11 Lookman ép.4, 18/11 Keïta ép.5, 19/11 Bounou ép.6, 20/11 Koulibaly ép.7, 21/11 Pépé ép.8, 22/11 Semenyo ép.9 -> la vidéo du 13/11 (Giroud ép.10) va au 23/11.
Compte mindset_24_officiel connecté à Metricool (même brand 7642566). Chaque vidéo validée part aussi en Reel (instagramData {type REEL, showReelOnFeed true, isAiGenerated false}),
programmée à 20h30 le LENDEMAIN du dernier Reel déjà programmé (getScheduledPosts), un seul Reel par jour. Métriques : IGEV01 followers, IGEV43/44 gagnés/perdus, IGRE* pour les Reels.

## Retour des chiffres du 08/11/2026 (IMPORTANT, enseignement 28 de PERFORMANCES.md)
- Les formats SANS PERSONNAGE (ligne 05/11, bd 06/11, score 07/11) ont fait ×3 moins de vues (≈ 270 / 264 / 106) que le plancher (~800–920). NE PLUS LES UTILISER.
- Toujours : décor de vie réel illustré + personnage « athlète » avec une animation NOUVELLE à chaque fois (pas de jonglage : valise, marche, escalier, porte, objets du quotidien…).
- Accroche = jugement universel dès 0 s (avant/avec le bandeau de série). Légende : commencer par la phrase choc, la série vient après.

## NOUVEAU VISUEL — décision utilisateur du 14/11/2026 : format HYBRIDE
Retour : « presque toutes nos vidéos portent cette animation-là » -> améliorer le visuel en continu.
- HYBRIDE retenu : 5–6 images/clips IA par vidéo pour les MOMENTS FORTS (accroche 0–3 s, situation de départ, chute/doute, CRI, sommet, regard final),
  générés GRATUITEMENT par l'utilisateur (Vidu, Dreamina/CapCut, Canva) et envoyés en pièce jointe ; Claude monte le reste avec le moteur amélioré.
  (Depuis la session cloud : quota Canva gratuit épuisé après 2 images/jour et téléchargement des médias Canva bloqué -> l'utilisateur fournit les fichiers.)
- Règles des images IA : personnage GÉNÉRIQUE (jamais la ressemblance du joueur réel), maillot sans numéro ni logo, aucun drapeau/écusson/marque/texte,
  format vertical 9:16. Si les images sont RÉALISTES : cocher « Contenu généré par IA » (isAigc true / isAiGenerated true) — À CONFIRMER avec l'utilisateur à la 1re vidéo hybride.
- Gabarit de prompt : « Cinematic digital painting, vertical 9:16: a young Black footballer (generic, not a real person), [couleur] jersey without number or logo, [ACTION + LIEU],
  [LUMIÈRE : night floodlight / golden hour / rain], volumetric light, dramatic, film still, no text, no logos. »
- Montage des images IA : mouvement de caméra (zoom lent, panoramique, parallaxe), coupe toutes les 1,5–2 s, flash/whoosh entre les plans.
- MOTEUR AMÉLIORÉ (render_tete_k.py = prototype du 14/11, à généraliser à tous les styles) : sous-titres KARAOKÉ (1–3 mots, gros, centre-bas, mot actif en jaune + pop),
  coupes rapides (plan large / plan serré qui alternent toutes les 1,8 s), étalonnage ciné (ombres sarcelle / hautes lumières orangées, contraste), flou de profondeur en plan serré,
  fuite de lumière chaude, grain + vignette. À ajouter : effets sonores (whoosh aux coupes, impact au cri, montée avant le cri). Attention : le zoom serré coupe le bandeau de série (le garder hors zoom).
- VOIX (14/11) : Sid indisponible (connecteur ElevenLabs à reconnecter + Speko exige une recharge de 5 $). Voix gratuite choisie par l'utilisateur : Soniox « Adrian »
  (Speko audio_synthesize voice "Adrian", model "tts-rt-v1", allowedProviders tts ["soniox"]) : grave, posée, pauses longues -> cutmap.py (pauses > 0,4 s -> 0,3 s) puis atempo ≈ 1,18.
  Écrire « Mindset vingt-quatre » en toutes lettres (sinon mal prononcé). Pas de balises [shouting] : le cri passe par le texte et l'image.

## STYLE « MANGA CARTES » (14/11/2026) — nouveau style principal, d'après la vidéo d'exemple de l'utilisateur
- Bibliothèque de poses du héros (générée par l'utilisateur sur Gemini, prompt unique « 12 images ») : manga/*.jpg
  (trophee, bras, courir, sac, visage, banc, pointe, genoux, frappe, tete, assis, croise) — manga au trait, gris, bandeau ORANGE, fond bleu nuit, 1152x2048.
  Héros générique (jamais la ressemblance du vrai joueur) ; dessins stylisés -> « Contenu IA » non coché.
- render_manga.py timing_voix.json sortie.mp4 : fond bleu nuit, cartes arrondies à bord lumineux qui rebondissent, pastilles, tampon rouge, loupe ronde,
  duel « VS » avec compteurs, plans plein écran pour l'accroche / le doute / le cri / le visage / « ET TOI ? », jauge ronde x/10 pour la question, karaoké.
  Les scènes s_* sont propres à l'histoire (marks) : les réécrire pour chaque épisode en réutilisant les poses. Rendu ≈ 3 min. Puis mux avec mix.wav.
- Pour varier : demander de nouvelles poses à l'utilisateur (même prompt, autres actions : gardien qui plonge, blessé au sol, valise, bus, signature de contrat…).

## FILM « KAÏ » — Épisode 1 en style manga animé (décision utilisateur du 14/11/2026)
- Même style que les 12 poses manga (Kaï = notre héros au bandeau orange, 14 ans). Histoire : kit Claude Docs https://claude.ai/artifact/Gr7uaU6QDS5booXaXDa7zL (10 plans, voix brouillon).
- Images : prompt unique film/prompt_gemini_film_kai_ep1.txt (20 images Gemini) = 6 DÉCORS sans personnage + 14 PERSONNAGES sur fond bleu nuit uni #181C28.
- Animation (pas de simples images fixes, demande utilisateur) : détourage des personnages par clé de couleur sur le fond bleu nuit -> personnages qui bougent
  SUR les décors (entrée, course, saut, tremblement, rebond), parallaxe décor/personnage, mouvements de caméra (travelling, zoom, orbite simulée), particules
  (sable, poussière, lumière), traits de vitesse, flash au cri, ralenti sur les buts, transitions façon manga (cases, volets). « Histoire imaginaire » à l'écran et en légende.
- 14/11 : film/ep1/ = 3 décors + 14 personnages Gemini (doublons retirés ; manquent la vue du quartier, la chambre et la ruelle), détourage rembg « isnet-anime »
  (pip install rembg onnxruntime) -> film/ep1/cut/*.png ; render_film.py (19 plans calés sur les mots : titre, Kalonia, matin, course vers la caméra, les grands
  qui rient, TROP PETIT, entraînement seul aller-retour, tournoi + recruteur qui marche, Zed, banc, Coach Baba + chrono, cri, BUT !, LUCARNE !, le recruteur pointe,
  le petit, abonne-toi, question, logo). Bande son : audio.py avec un timing_voix.json adapté (coach = « explode » pour la montée). Rendu ≈ 6 min.
  Voix PROVISOIRE Soniox « Adrian » : l'utilisateur veut SID pour tout le film -> dès la recharge Speko (5 $), régénérer la voix Sid, retranscrire, refaire words.json et relancer.

## Retour utilisateur du 15/11/2026 sur KAÏ ép. 1 (v1 Soniox NON publiée)
- Animation jugée BONNE, mais l'histoire va TROP VITE : on ne voit pas COMMENT il devient fort. Refaire l'épisode avec un vrai ARC D'ENTRAÎNEMENT
  (il s'entraîne, échoue, recommence, progresse… plusieurs séquences) puis les entraînements PAIENT à la fin.
- Modèle narratif voulu (comme les animes de sport : héros presque nul au départ, tout le monde se moque, il progresse au fil des épisodes, passe à l'étape suivante) :
  ouverture très forte dès la 1re seconde (« cold open »), puis progression lente. S'inspirer de la STRUCTURE seulement (jamais de personnages, designs, noms, musiques ou plans copiés d'une œuvre existante).
- NE PLUS afficher « Histoire imaginaire » à l'écran : présenter KAÏ comme un vrai FILM D'ANIMATION produit par Mindset 24. Honnêteté conservée : ne jamais dire « histoire vraie » pour Kaï ; légende du type « Film d'animation Mindset 24 ».
- VOIX : l'utilisateur n'a pas aimé la voix Soniox « Adrian ». PRIORITÉ : notre propre générateur de voix (voix open source utilisables sans limite).
  Prototype du 15/11 : Piper (piper-tts, open source) dans la session cloud, voix françaises « tom » (licence AGPLv3) et « upmc/pierre » (CC BY-SA 4.0), modèles téléchargés depuis les releases GitHub de k2-fsa/sherpa-onnx (tts-models) ; HuggingFace est BLOQUÉ depuis la session cloud.
  Clonage de voix : uniquement avec une voix dont la licence l'autorise ou une personne consentante (jamais la voix Sid d'ElevenLabs ni une voix de comédien sans accord).

## LIMITE METRICOOL (forfait GRATUIT) — 16/11/2026
- 20 publications par MOIS maximum (mail Metricool « limite mensuelle » : 16 le 13/11, 19 le 15/11). Au-delà, plus rien ne se publie avant le mois suivant.
- CONSTAT 17/11 : la limite était DÉJÀ atteinte le 15/11 (TikTok Kaï + Reel Kanté = 20e/21e) : le TikTok du 16/11 ET le Reel Mendy ont échoué (« You have reached your Metricool account limit »). Tous les posts Metricool échoueront jusqu'au 01/12.
- Décision utilisateur du 16/11 : PRIORITÉ TikTok. Le TikTok du 16/11 passe à 20h30, le Reel Mendy décalé à 21h30 (sans garantie). Du 17/11 au 30/11 : NE PLUS programmer via Metricool ; envoyer la vidéo + la légende + le 1er commentaire à l'utilisateur pour qu'il publie lui-même dans l'app TikTok (et Instagram), sauf s'il passe à un forfait payant. Les Reels déjà programmés (17/11 -> 25/11) risquent d'être bloqués : vérifier leur statut et prévenir l'utilisateur. Reprise normale le 01/12.
- NOUVEAU PERSONNAGE (16/11) : l'utilisateur ne veut plus du héros manga au bandeau orange (« déjà venu pour notre fond », c'est Kaï). Utiliser le personnage cartoon perso2/ (perso_nadi.py) ou en créer un autre ; render_manga2.py lit perso2/.

## BUFFER (remplace Metricool jusqu'au 01/12/2026) — mis en place le 17/11
- Compte Buffer GRATUIT de l'utilisateur (3 canaux, 10 posts programmés max PAR canal, pas de limite mensuelle). Piloté via le connecteur Zapier (selected_api BufferCLIAPI, action « update » / tool buffer_add_to_queue, connexion 02504dee-fc07-8e29-8700-348a77723e2d).
- organizationId 6afc17d1a266df30d80afeed ; TikTok mindset24officiel = channelId 6afc189fece6dfde5ff4adb9 ; Instagram mindset_24_officiel = channelId 6afc1a25ece6dfde5ff4c37b.
- TikTok : params {organizationId, channelId TikTok, attachment "video", method "schedule", text = légende, dynamic_properties {video = lien raw GitHub, scheduling_type "direct", scheduled_at "AAAA-MM-JJT20:30:00+00:00"}}. PAS de case « Contenu IA » via Zapier (OK pour nos dessins stylisés ; pour un film réaliste/IA, publier à la main).
- Instagram Reel : même chose + dynamic_properties {ig_post_type "reels", ig_share_to_feed "true"}. Pas de flag isAiGenerated via Zapier -> les vidéos à étiqueter IA (Kaï) se publient À LA MAIN.
- (25/12) Dernier Reel programmé : 30/12 Stallone ép. 44 -> prochain Reel = 31/12. (23/12 : 29/12 Serena ép. 43.) TikTok du 23/12 au 31/12 via Buffer (direct), reprise Metricool le 01/01.
- File Buffer au 18/11 : TikTok ép. 12 Slimani 18/11 20h30 ; Reel Slimani 27/11 (Instagram 9/10 places). Au 17/11 : TikTok ép. 11 Ndiaye 17/11 20h30 ; Reels 17/11 Mendy ép.3, 18/11 Lookman ép.4, 19/11 Keïta ép.5, 20/11 Bounou ép.6, 21/11 Koulibaly ép.7, 22/11 Pépé ép.8, 23/11 Semenyo ép.9, 24/11 Giroud ép.10, 25/11 LIBRE (Kaï ép.1 à publier à la main avec l'étiquette IA), 26/11 Ndiaye ép.11 -> le prochain Reel ira au 27/11. Instagram = 9/10 places utilisées : une place se libère chaque soir.
- Les posts Metricool encore « en attente » (17/11 -> 25/11) échoueront (limite) : ce n'est pas grave, Buffer les remplace. Le commentaire épinglé / réponses aux commentaires : impossible via Zapier, l'utilisateur répond lui-même (boîte de réception Buffer ou apps).

## RETOUR UTILISATEUR 17/11/2026 (IMPORTANT) — affichage
- L'utilisateur N'AIME PAS le système « cartes / images recadrées » (manga cartes, depuis le film du 14–15/11). Revenir au système des anciennes vidéos : MOTEUR 3D PLEIN ÉCRAN
  (render_3d / cage / essai : décor illustré en plein écran, héros qui se déplace en profondeur, caméra qui bouge, textes en haut, sous-titres en bas).
- Ép. 12 (Ounahi) refait avec render_ounahi3d.py = moteur de render_essai.py + scènes nouvelles + personnage SILHOUETTE LUMINEUSE (player() recoloré crème + halo chaud),
  décors : stade amateur sous la neige, stade au couchant (Maroc), campagne dorée, route des divisions, stades générique/grand stade.
- Personnages : jamais le héros du film (Kaï) dans la série ; l'utilisateur aime les silhouettes lumineuses minimalistes (vidéo TikTok de référence du 17/11). Les personnages manga/cartoon en cartes sont abandonnés.
- Voix : l'utilisateur veut une voix « pas trop IA » ; choisie le 17/11 : Azure « Marc » (fr-FR-Marc:MAI-Voice-2.1, servie en DragonHD) via Speko audio_synthesize (constraints.allowedProviders.tts ["azure"]), texte sans balises ; cutmap pauses > 0,4 s -> 0,3 s, atempo ≈ 1,05.


## RETOUR UTILISATEUR 19/11/2026 — « changer de scénario, de paysage »
- Trop de STADES d'une vidéo à l'autre. Ép. 13 v2 (render_ounahi13v2.py) : 7 paysages différents, un par moment de l'histoire
  (canal d'hiver aux maisons à colombages la nuit, ville blanche de Casablanca au bord de l'océan, plage au lever du soleil,
  baie à marée basse avec un rocher-village (gris, nuit, doré pour la révélation au cri), désert de nuit avec un stade lumineux à l'horizon,
  port au coucher du soleil, toits de la ville blanche la nuit avec guirlandes et feux d'artifice). Un seul plan de stade (le but).
- RÈGLE : chaque épisode = des PAYSAGES liés aux vrais lieux de l'histoire (ville natale, pays d'arrivée, mer/montagne/désert…), le stade seulement pour le moment du match.
  Fonctions réutilisables : make_canal, make_medina, make_beach, make_bay, make_desert, make_harbor, fireworks(), train().
- 19/11 (suite) : demande « un très bon visuel qui attire l'attention ». Canva : generate-image ET create-design refusés (« quota_exceeded », crédits IA épuisés) ;
  générateurs d'images externes bloqués par le proxy (pollinations 403). -> v3 render_ounahi13v3.py = v2 + moteur ciné de render_tete_k.py
  (sous-titres KARAOKÉ gros, mot actif en jaune ; étalonnage sarcelle/orange ; fuite de lumière ; flou de profondeur ; plans serrés/larges alternés toutes les 1,8 s, zoom serré limité à ×1,08 pour ne pas couper les titres).
  À faire dès que les crédits Canva reviennent : images IA cinématiques (format hybride, voir plus haut).
- 19/11 (v4) : IMAGES IA ENFIN POSSIBLES via le connecteur personnalisé « HF Images » (URL https://huggingface.co/mcp?login, ajouté par l'utilisateur ;
  le connecteur Hugging Face officiel impose gradio=none). Outils : mcp__HF_Images__gr1_flux_1_krea_dev_infer (FLUX.1 Krea, 768x1344, très réaliste)
  et gr2_z_image_turbo_generate. L'image revient dans la réponse et est enregistrée dans tool-results (.webp) -> copier dans ia13/.
  QUOTA ZeroGPU GRATUIT : ~6 images par jour (épuisé à la 7e). Les images contiennent souvent des LOGOS (virgule de marque, écusson, numéro, texte sur sac) :
  mettre « plain blank unbranded cotton t-shirt, no logo, no number » + vérifier chaque image et effacer les marques (cv2.inpaint) ; flouter les panneaux publicitaires.
  render_ounahi13ia.py = moteur v3 (karaoké, étalonnage) + 1 image IA plein écran par scène avec Ken Burns (kb()), particules, textes par-dessus.
  Images RÉALISTES = cocher « Contenu généré par IA » (TikTok + Instagram) -> Buffer/Zapier ne sait pas le cocher -> publication MANUELLE par l'utilisateur.
- PUBLICATION D'UNE VIDÉO À IMAGES IA RÉALISTES : Buffer/Zapier n'a pas de case IA -> programmer en scheduling_type "reminder" (notification) :
  l'utilisateur reçoit la notification à l'heure et publie depuis l'app TikTok/Instagram en cochant « Contenu généré par IA ».
- VOIX à tester si l'utilisateur veut changer : xAI « leo » (constraints tts ["xai"], voix forte/autoritaire), Inworld « Mathieu » (["inworld"]) — échantillons envoyés le 19/11, Marc gardé.
- RÈGLE UTILISATEUR (19/11, après l'échec du mode notification) : « je ne dois pas intervenir lors de la publication ». -> JAMAIS de mode reminder/notification,
  JAMAIS d'images photo-réalistes : les images IA doivent être des ILLUSTRATIONS (prompt « painterly cinematic digital illustration / concept art, visible brush strokes, not a photo »)
  ou stylisées après coup (stylisation cv2 + xphoto.oilPainting + contours, voir ia13s/) -> publication 100 % automatique via Buffer direct, case IA non cochée (conforme CONFORMITE.md : animation stylisée).

## 21/11/2026 — ép. 15 « nesyri15 » (images IA stylisées n°2)
- render_nesyri15.py = render_ounahi13ias.py (moteur karaoké + étalonnage + Ken Burns) + bloc final propre à l'épisode (IA = ia15s/, scènes réécrites, SCENES redéfini, toise gauge(), strike(), s_abonne avec le teasing du lendemain).
- Images : 6 FLUX.1 Krea + 1 Z-Image Turbo (le 2e outil HF a son propre quota : utile quand FLUX est épuisé). Retouche systématique : cv2.inpaint des numéros/virgules/écussons + flou des panneaux, puis stylisation (cv2.stylization + xphoto.oilPainting + contours) -> ia15s/.
- ElevenLabs : connecteur « requires additional permissions » (à reconnecter par l'utilisateur) -> Azure Marc via Speko. Transcription Speko : « En-Nesyri » sort « en Assyrie » -> corriger dans w2.

## 22/11/2026 — KAÏ ép. 2 (retour utilisateur)
- L'utilisateur veut des IMAGES GÉNÉRÉES (HF Images FLUX) pour le film : garder le PERSONNAGE PRINCIPAL (Kaï : peau brun foncé, bandeau ORANGE), mais on peut changer sa tenue et ses tresses ; CHANGER les personnages secondaires et les environnements à chaque épisode pour que ce soit cohérent et soigné.
- Look de Kaï adopté le 22/11 : tresses collées (cornrows) + bandeau orange, t-shirt blanc uni (match) / sweat à capuche gris-blanc (entraînement), short marine. Prompt type : « Manga ink illustration, black and white pen linework with screentone shading and orange accents, vertical: a 14-year-old Black African boy footballer, dark brown skin, black hair in neat cornrow braids, bright orange headband, plain white t-shirt, navy shorts, … No text, no logos. »
- Quota FLUX ≈ 7 images/jour : prévoir 6–7 plans clés (portrait, décor d'arrivée, rivaux, entraînement, adversaire, frappe, coach) + Ken Burns (render film/ep2/render_kai2.py, partie « v2 »). Vérifier et effacer numéros/écussons/marques/panneaux (cv2.inpaint/flou).
- Le connecteur ElevenLabs génère Sid mais l'audio (elevenlabsusercontent.com) est BLOQUÉ par le proxy : ne pas générer via ce connecteur (crédits perdus) ; voix Azure Marc via Speko.

## DÉCISION UTILISATEUR 23/11/2026 — FIN DES FOOTBALLEURS (IMPORTANT)
- « On a assez fait les footballeurs. Le projet, c'est le mindset, le réveil du mental : on n'est pas obligé de rester sur le football. »
- Choix de l'utilisateur : VRAIES HISTOIRES HORS FOOTBALL. À partir de l'ép. 17 (24/11), plus aucun footballeur.
  Domaines : entrepreneurs, artistes/musiciens, écrivains, scientifiques, inventeurs, cuisiniers, athlètes d'AUTRES sports…
- On garde la série « ILS ONT FAILLI ABANDONNER » (le nom convient à tous les domaines) et sa numérotation (ép. 17 = 1re histoire hors foot, promise dans l'ép. 16).
- On garde la recette : jugement reçu dès 0 s -> refus d'abandonner -> réussite, faits vérifiés par recherche web, question « sur 10 » courte, 1er commentaire qui invite à raconter.
- Accroche universelle (pas « footballeur ») : un jugement ou une situation que TOUT LE MONDE a vécu (« trop vieux pour commencer ? », « tout le monde t'a dit non ? », « fauché ? », « viré ? »).
  SEO : remplacer les recherches foot par des mots mindset (« comment ne pas abandonner », « réussir en partant de rien », « motivation », « confiance en soi »).
- CONFORMITE.md s'applique toujours : pas de politiciens, pas de personnes controversées, rien de santé/argent facile/crypto/paris. Un entrepreneur : ne jamais promettre de revenus, ne pas montrer d'argent comme objectif.
  Les marques ne sont jamais à l'écran ni en hashtag (dire le nom de l'entreprise à l'oral seulement si c'est indispensable et vérifié).
- Décors : toujours liés aux vrais lieux de l'histoire (atelier, cuisine, garage, studio, salle de classe, rue…), plus de stades.
- Film Kaï du dimanche : à rediscuter avec l'utilisateur (ép. 1 = 244 vues, ép. 2 = 138 vues à 12 h).

## DÉCISION UTILISATEUR 24/11/2026 — PRIORITÉ AU MONDE PROFESSIONNEL / BUSINESS
- Réponse à l'ép. 17 (Olajuwon, basket) : « certes dans le monde professionnel, business, ainsi de suite. Donc, tu réfléchis comme ça. »
- -> Les prochains épisodes de « ILS ONT FAILLI ABANDONNER » privilégient des VRAIES histoires du monde PROFESSIONNEL : entrepreneurs, créateurs d'entreprise, carrières (licencié, refusé, faillite, parti de rien…), plutôt que le sport.
- CONFORMITE.md toujours : pas de politiciens ni de personnes controversées, jamais de promesse d'argent facile ni de montants mis en avant comme objectif, marques dites à l'oral seulement si indispensable (jamais à l'écran ni en hashtag), faits vérifiés par recherche web.
- Accroche = jugement/situation de travail que tout le monde vit (« Viré ? », « Tout le monde t'a dit non ? », « Fauché ? », « Trop vieux pour lancer ton projet ? »). Décors : bureau, atelier, garage, cuisine, boutique, rue… SEO : « réussir en partant de rien », « entrepreneur », « motivation business ».

## DÉCISION UTILISATEUR 25/11/2026 — 1 ÉPISODE FOOTBALL PAR SEMAINE
- Contexte : message privé d'un jeune footballeur abonné (« je suis dans une phase très difficile dans le foot… tes vidéos m'aident vraiment ») -> le football reste le cœur du public (recherches « réussir un essai foot », « commencer le foot tard »).
- Planning : la priorité reste aux histoires BUSINESS / monde professionnel (décision du 24/11), MAIS garder UN épisode FOOTBALL par semaine (vraie histoire d'un footballeur, toujours à racines africaines si possible, faits vérifiés, CONFORMITE.md) pour ne pas perdre ces abonnés.
- Idée validée à proposer : vidéo-réponse « Tu traverses une phase difficile dans le foot ? » (sans nommer l'abonné, ou avec son accord).

## 26/11/2026 — ép. 19 « blakely19 » (1re histoire business, 1re HÉROÏNE)
- render_blakely19.py = render_kipchoge18.py + bloc final : silhouette lumineuse féminine (queue de cheval dessinée depuis JT["head"] dans _PLAYER0), décors make_corridor (portes door_swing qui claquent, DOORZ), make_exam, make_flat, make_factory (rain/gold), make_store ; objets card_tear, scissors, tights, jar, phone, heart, globe, light_door.
- Voix : elevenlabsusercontent.com toujours bloqué (403) -> Azure Marc via Speko. La transcription Speko s'arrête avant « Mindset 24… » : temps du slogan ajoutés à la main dans w2 (énergie du signal).
- Clone de la branche mindset24-videos : utiliser --filter=blob:none --no-checkout + sparse-checkout (le clone complet dépasse 2 min) puis git add --sparse.
- Buffer Instagram limité à 10 posts programmés : si la file est pleine au moment du « publie », programmer un rappel de session (send_later) juste après la publication du Reel du soir pour ajouter le nouveau Reel.


## DÉCISION UTILISATEUR 27/11/2026 — UNIQUEMENT DES PERSONNES TRÈS CONNUES DU GRAND PUBLIC
- « Prends des personnes qui sont connues… pas seulement des personnes célèbres que les gens ne connaissent pas. Des grandes célébrités qui ont mené une vie difficile, qui ont failli abandonner. »
- -> Pour « ILS ONT FAILLI ABANDONNER », choisir des NOMS que tout le monde reconnaît (public francophone / africain) : grandes stars mondiales du business, du cinéma, de la musique, du sport…
  Plus de personnes « célèbres dans leur milieu » mais peu connues du grand public (ex. un fondateur dont on connaît la marque mais pas le visage, un footballeur de second plan).
- Toujours : vraie vie difficile / échec réel -> refus d'abandonner -> réussite, faits vérifiés par recherche web, CONFORMITE.md (pas de controverse, pas de politicien, rien de privé ou de santé).
- Test avant de choisir : « est-ce que mon public reconnaîtrait ce nom ou ce visage sans explication ? » Si non, prendre quelqu'un d'autre.

## 30/11/2026 — ép. 22 « oprah22 » (Oprah Winfrey)
- render_oprah22.py = render_disney22.py jusqu'au bloc ép. 22 (coupé avant « ATE_N = make_atelier ») + bloc final propre à l'épisode : héroïne à queue de cheval (override _PLAYER0 de l'ép. 19 recopié), décors make_newsroom (night/dark/gold) + onair() voyant « EN DIRECT », make_farm (+ old_tv), make_baltimore, make_talkset (dark/gold, hands() public qui applaudit), make_chicago (night/gold, snow()), bars() graphique d'audiences, tvwall() mur de téléviseurs, crown(), calendar_flip(). make_video.sh connaît « oprah22 ».
- Kaï ép. 3 (29/11) et Disney ép. 22 NON publiés (pas de validation) : aucun TikTok le 29/11.
- Voix Azure Marc 119 s brut : couper 1–2 phrases (cutmap.py accepte des coupes explicites début:fin) plutôt que dépasser ×1,22.

## 06/12/2026 — ép. 26 « einstein26 » (Albert Einstein)
- render_einstein26.py = render_rock25.py jusqu'au bloc ép. 25 (head -n 5070) + bloc final : make_zurich (dusk/night), make_amphi (dark/gold), make_garret (night/dark, lucarne masquée), make_patent (day/night/gold), make_bern (night), make_cosmos (gold/blue), make_ceremony ; objets diploma(), letter() (croix rouge animée), sheet(), formulas() (police DejaVu : Poppins n'a pas Δ, λ, ν, ′), medal(), lamppost(). make_video.sh connaît « einstein26 ».
- Tampons sur fonds CLAIRS (bureau de jour, amphi doré, salle dorée) : jamais ICE ni GOLD (illisibles) -> rouge foncé (190, 30, 40) ou bleu (30, 70, 190) + dim() léger derrière les titres.
- Voix Azure Marc 110,5 s brut -> cutmap ×1,15 = 73,4 s ; la transcription Speko a encore sauté « Mindset 24 » (ajouté à la main d'après l'énergie du signal).

## 07/12/2026 — ép. 27 « spielberg27 » (Steven Spielberg)
- render_spielberg27.py = render_einstein26.py (head -n 5325 : garde les helpers de l'ép. 26 lamppost/diploma/letter/medal/make_ceremony, sans instancier ses décors) + bloc final : make_suburb (désert d'Arizona), make_campus (night/gold) + gate() grille qui se ferme, make_longbeach, make_den (chambre sombre) + projector(), make_lot (plateaux de tournage night/gold) + clap(), camera8() ; réutilise make_cinema/beam/screen_glow (ép. 22), make_studio/screens (ép. 20), make_la. make_video.sh connaît « spielberg27 ».
- Tampons sur écran de cinéma / cérémonie (fonds clairs) : rouge foncé + dim() 0,25–0,3.
- Voix Azure Marc 97,1 s brut (texte plus court que l'ép. 26) -> cutmap ×1,15 = 73,0 s ; transcription Speko complète cette fois (slogan inclus).

## DÉCISION UTILISATEUR 08/12/2026 — PERSONNAGE ET ANIMATIONS DE L'ARTEFACT « MINDSET 24 COACH » (à partir de l'ép. 29, 09/12)
- « Pour la vidéo de demain, tu utilises l'animation qu'on a mise dans notre artefact […] là où il tire le ballon contre le mur. Ces genres de personnages-là sont bons. Si c'est le football, tu utilises ça ; si c'est le business, encore la même chose. » -> MÊME personnage, MÊME manière d'animer pour TOUS les épisodes (foot, business, musique…).
- Artefact source : https://claude.ai/artifact/6A3THedpzvmicFnsYFY8M5 (onglet « Ma semaine » > « Voir les gestes ») : silhouette crème de profil, ARTICULÉE (cuisse + tibia, bras + avant-bras, tronc, tête ronde), chaque articulation animée par une suite d'angles en boucle (ex. « mur » : la jambe arme et frappe, le ballon doré part vers le mur et revient).
- Porté en Python : fig_artifact.py -> fig(img, x, y, s, o, t) dessine le personnage ; draw_preset(img, nom, t, x0, y0, s) rejoue les gestes de l'artefact (mur, jongle, controle, sprint, slalom, match, genoux, depart, stretch, respire, parler, vente, cible, offre, carnet, debout, tete_basse, victoire). Aperçu envoyé le 08/12 (apercu_personnage_artefact.mp4).
- À faire dans render_<ep>.py : remplacer P()/player() (silhouette lumineuse) par fig() (échelle ≈ 8–9 pour un personnage de ~550–600 px), garder décors, textes, tampons, karaoké, caméra ; écrire de NOUVEAUX préréglages au même format pour chaque histoire (ex. musique : guitare, chanter, marcher dans la rue ; business : téléphone, signer, présenter) plutôt que des poses figées. Toujours un geste animé (pas de personnage immobile).

## DÉCISION UTILISATEUR 12/12/2026 — STYLE « NÉON » (vidéo de référence envoyée par l'utilisateur)
- « Utilise la même animation » : monde NOIR en FIL DE FER ORANGE lumineux, sol quadrillé en perspective qui brille, horizon orange, personnage de l'artefact recoloré en ORANGE lumineux (halo), personnages secondaires = pictogrammes BLANCS, écrans de mots géants blancs/orange sur noir, tunnel de vitesse orange au cri. Inspiration de STYLE seulement (jamais les plans, textes, objets ni le nom du compte de référence).
- render_curie32n.py (style « curie32n ») = render_curie32.py + bloc « NÉON » : _nbase()/_nfin() (grille + lueur), _box() (boîte en fil de fer posée au sol), picto() (pictogramme blanc), décors n_univ, n_warsaw, n_secret, n_manor, n_paris, n_garret, n_amphi, n_shed, n_cere, n_stairs (escalier de lumière en spirale), tunnel(), bigword() ; _CREAM réassigné en orange (FG2 lit la variable globale). Tampons : jamais rouge foncé ni bleu sur le noir -> orange NE / NE2, RED2 ou GOLD.
- À réutiliser pour les épisodes suivants : copier le bloc NÉON et écrire les décors en fil de fer liés aux vrais lieux de l'histoire.

- RETOUR UTILISATEUR 12/12 (IMPORTANT) : ce qu'il voulait de la vidéo de référence, c'est le DÉPLACEMENT DU PERSONNAGE (« il se déplace comme un humain à l'intérieur d'un champ »), pas seulement le décor néon.
  -> render_curie32m.py (style « curie32m ») = curie32n + bloc « MARCHE HUMAINE » : nouveau PICTOGRAMME 3D (tête ronde séparée, tronc arrondi, membres épais) PIC() avec squelette 3D (_pose/_joints) :
  cycle de MARCHE (bras/jambes opposés, genou qui plie en oscillation, rebond du bassin 2×/cycle, roulis), COURSE, MONTÉE d'escalier, assis/écrit/a froid/triste, debout qui respire, poing levé, montre, lève une fiole.
  track(k, pts) : le personnage VOYAGE dans le décor (points (t, xw, z, action, cap)), se tourne dans le sens de la marche (de dos / profil / face), la phase du pas suit la distance (pieds qui ne glissent pas).
  REFLET sur le sol, halo, figurants = mêmes pictogrammes en BLANC (crowd()), et la CAMÉRA SUIT le personnage (_follow dans CAMF). CHAR[type] = trajectoire de chaque scène.
  À GARDER pour tous les épisodes suivants : copier le bloc et écrire les trajectoires de chaque scène (toujours un déplacement humain dans l'espace, jamais un personnage figé).

## DÉCISION UTILISATEUR 12/12/2026 — STYLE DÉFINITIF (« à partir d'aujourd'hui, toutes nos vidéos porteront cette animation »)
- TOUTES les vidéos utilisent désormais le style de l'ép. 32 v3 (render_curie32m.py) : monde NOIR en fil de fer ORANGE (sol quadrillé lumineux), PICTOGRAMME 3D orange qui se DÉPLACE COMME UN VRAI HUMAIN (marche, course, escalier, assis…, trajectoires dans la profondeur, caméra qui suit, reflet), figurants en pictogrammes BLANCS, mots géants, tunnel de vitesse au cri.
- Pour chaque nouvel épisode : copier render_curie32m.py, garder les blocs NÉON + MARCHE HUMAINE, écrire de nouveaux décors en fil de fer liés aux vrais lieux et de nouvelles trajectoires CHAR[type] (le personnage doit toujours se déplacer dans l'espace). Rendu ≈ 10 min (les foules de pictogrammes ralentissent : 16 max).
- Encodage final : lancer ffmpeg avec setsid nohup (un ffmpeg lancé en arrière-plan simple est tué à la fin de la commande Bash).


## 16/12/2026 — ép. 36 « lewandowski36 »
- Nouvelles fonctions réutilisables dans render_lewandowski36.py : pose « kick » + shoot() (frappes répétées vers le but, ballon dans la profondeur, filet), n_goal(level 1–3) (terrain vu derrière le tireur), giants() (petit héros entouré de géants), road() (route animée + voiture), n_village, n_exit, n_bench, goals_row() ; stamp() redéfini avec une PLAQUE SOMBRE (les tampons dorés étaient illisibles devant les tribunes lumineuses) ; TX limité à 880 px (le plan serré ×1,08 coupait les bords). flashes() dessine de gros points blancs au sol : ne pas l'utiliser avec le style néon. Rendu ≈ 17 min + encodage 4 min.
- Followers et vues quand Metricool est en retard : Buffer (Zapier, action « sent », params organizationId + channelId au premier niveau).

## 17/12/2026 — ép. 37 « lee37 »
- Nouvelles fonctions réutilisables dans render_lee37.py : pose « form » + fight() (enchaînement d'art martial en boucle), pose « tray », voice(img, x, y, t, broken) (ondes de voix), clapper(), _fstar() (étoile au sol), _ship(), n_casting, n_dock, n_resto, n_alley, n_bedroom, n_ocean, n_jungle, n_hk, n_boulevard ; bigword() avec tunnel et marges.
- Rendu 2× plus rapide : lancer DEUX rendus en parallèle (t_from t_to : 0–34 s et 34–fin), puis concaténer avec ffmpeg -f concat.
- Toujours lire la transcription en entier : la voix Azure peut répéter une phrase ou ajouter un passage parasite (couper avec cutmap début:fin).
- STRUCTURE v2 demandée par l'utilisateur le 17/12 (« commence par l'annonce et l'abonnement ») : accroche 0–7 s -> « Abonne-toi : demain… » -> titre de série + histoire -> question à 2 choix liée à l'histoire vers 65–70 % -> fin de l'histoire -> rappel court de la question -> slogan. Scènes « abonne » (2e), « choix » + duo() et « question » dans render_lee37.py. L'utilisateur n'a PAS encore dit si elle devient la règle : lui redemander s'il n'a pas répondu, et comparer les commentaires.

## 18/12/2026 — ép. 38 « bolt38 »
- Nouvelles fonctions réutilisables dans render_bolt38.py (= render_lee37.py head -n 8741 + bloc) : race() (sprint face caméra, ground() qui défile), poses « limp » et « start », boo(), chrono(), shoe(), medals(), fans(), speedlines(), n_track(kind), n_jam(). Bandeau de série descendu à y = 125 (il était coupé en plan serré).
- Contrôle rapide : shots.py (rendre quelques images avant le rendu complet) -> 2 rendus parallèles (0–37, 37–fin) ≈ 12 min + encodage 4 min.
- LIMITE METRICOOL : ≈ 15 TikTok déjà publiés en décembre (plafond gratuit 20/mois) -> atteint vers le 22–23/12 ; prévoir Buffer pour la suite.

## 19/12/2026 — ép. 39 « atkinson39 »
- Nouvelles fonctions réutilisables dans render_atkinson39.py (= render_bolt38.py + bloc) : face() (visage-émoticône générique animé, liste FACES), poses « laugh » et « silly », haha(), kids(), public(), curtain() (rideau), globe(), bolt_(), n_yard, n_oxford, n_mirror, n_theatre, n_montreal, n_london. La tête du héros est toujours à l'horizon (y ≈ 880) : placer les grands objets au-dessus de y = 840.

## 20/12/2026 — ép. 40 « gaga40 »
- Nouvelles fonctions réutilisables dans render_gaga40.py (= render_atkinson39.py + bloc) : héroïne (skirt=True), pose « keys », piano(), keyboard(), notes(), page() (groupe en ligne générique), disc() (disque qui se brise), radio(), waves_(), escalier du classement (STEPS), sea() (foule immense en perspective), n_newyork, n_room, n_campus, n_rio. Rendu en 2 parties parallèles (0–36, 36–fin) ≈ 11 min + encodage 4 min.

## 21/12/2026 — ép. 41 « vandijk41 »
- Nouvelles fonctions réutilisables dans render_vandijk41.py (= render_gaga40.py head -n 9976 + bloc) : pose « wash » (fait la plonge), plates() (piles d'assiettes + bulles), steam(), windmill() (moulin générique animé), railtrain() (train sur l'horizon), n_kitchen (plonge de restaurant), n_breda (canal à pignons à redans, vélos), n_polder (plaine du nord + moulins), n_glen (Écosse : montagnes, loch, ruine), toise lumineuse sans chiffre (le héros grandit, hs 0,88 -> 1), badge « C » de capitaine. headline() de la question limité à 860 px (« LÂCHE / PROUVE » était coupé par le zoom).
- LIMITE METRICOOL : 19 TikTok publiés en décembre après le 21/12 -> le TikTok du 22/12 sera le 20e et DERNIER du mois ; à partir du 23/12 : TikTok via Buffer (direct) jusqu'au 01/01.
- Retouche rapide sans tout refaire : re-rendre seulement la fin (t_from), couper la partie précédente avec ffmpeg -t (ré-encodage crf 12), concaténer avec ré-encodage, puis mux.

## 22/12/2026 — ép. 42 « curry42 »
- Nouvelles fonctions réutilisables dans render_curry42.py (= render_vandijk41.py head -n 10354 + bloc) : poses « jshot » (tir en suspension en 4 temps, période SHOT_T = 1,6 s), « lowshot », « dribble » ; _H(..., shot="in"/"out", dribble=True) dessine le ballon (en cloche vers RIM(), filet qui s'illumine ou rebond sur l'arceau) ; hoop(), n_court("gym"/"arena", gold, dark) avec ZB/RIM_H, n_charlotte(), gate_n() (grille lumineuse orange, la gate() d'origine est invisible sur fond noir), tall_mates(), miss_marks().
- J["handR"] renvoyé par PIC a 3 coordonnées : utiliser J["handR"][:2].
- CONFORMITE : un nom d'université/équipe ne va jamais en tampon à l'écran (stamp « DAVIDSON » remplacé par « IL Y VA »), seulement à l'oral.
- Metricool : le TikTok du 22/12 est le 20e et dernier de décembre -> du 23/12 au 31/12, TikTok via Buffer (direct, channelId 6afc189fece6dfde5ff4adb9) ; reprise Metricool le 01/01.

## 23/12/2026 — ép. 43 « serena43 »
- Nouvelles fonctions réutilisables dans render_serena43.py (= render_curry42.py head -n 10756 + bloc) : poses « swing » (coup droit, période SW_T = 1,5 s), « serve », « ready » ; _racket(d, J, s) (raquette dans la main droite, dans l'axe de l'avant-bras), tball() (balle de tennis), _H(..., rally=True) (balle qui arrive puis repart dans la profondeur), n_publiccourt(dark, gold) (court fissuré CRACKS, grillage _fence, palmiers _palm, lampadaires _lamp), shards(), flicker(), crate(), n_centre (court central + tribunes), n_compton, book(), bookscreen(), newspaper(), cups(), duo43(). Rendu 2 parties parallèles (0–37, 37–fin) ≈ 14 min + encodage 4 min.
- ElevenLabs : elevenlabsusercontent.com toujours 403 depuis la session cloud -> Azure Marc via Speko.

## 24/12/2026 — ép. 44 « stallone44 »
- Nouvelles fonctions réutilisables dans render_stallone44.py (= render_serena43.py head -n 11000 + bloc) : pose « box » (garde + directs du gauche/droit + esquive, période BOX_T = 1 s, gants rouges dessinés par _H), pose « kneel », dog() (chien en fil de fer : walk / sit / stand, run=True), n_ring(gold, dark), n_flat44(dark), n_office44(gold), arrow_up(), scripts() (lettres barrées), counter_big().
- ATTENTION : l'ép. 43 a redéfini _palm(d, x, base, hgt, a, col) -> n_boulevard() plante (« tuple cannot be interpreted as an integer ») : restaurer _palm37 (signature de l'ép. 37) le temps de construire le décor, puis remettre _palm43.
- Voix Azure Marc : ≈ 1 690 caractères = 126 s brut (trop long) ; viser ≈ 1 430 caractères (≈ 113 s brut -> ×1,10 ≈ 74 s). Une 2e transcription Speko avec keywords (modèle meta) corrige les nombres (« cent six dollars »).

## 25/12/2026 — NOUVELLE VOIX (choix utilisateur)
- L'utilisateur voulait la voix de lecture de l'application Claude (inaccessible). Parmi 3 échantillons (Onyx / Mathieu / Etienne), il choisit **A = OpenAI « Onyx »** : Speko audio_synthesize {voice "onyx", constraints.allowedProviders.tts ["openai"], model servi gpt-4o-mini-tts, instructions = « Narrateur français grave et intense de vidéo de motivation : rythme soutenu, ton percutant, la phrase en majuscules criée avec énergie, la fin sérieuse et posée. »}. Remplace Azure Marc pour les prochains épisodes.
- ATTENTION : sur un texte de ~1 460 caractères, gpt-4o-mini-tts a COUPÉ la fin (« change ta vie » manquant) : toujours vérifier la fin (énergie du signal + transcription) ; si coupé, régénérer « Mindset 24. Change ton mental. Change ta vie. » à part et le recoller (≈ 0,3 s de silence).
- La transcription Speko entend « allait rejeter » pour « avait rejetée », « 100 $ » pour « cent six dollars », « Les » pour « Des » : construire w2 à partir du texte attendu + horodatages de la transcription.
- Harrison Ford a déjà été l'ép. 30 (10/12) : vérifier HISTORIQUE.md avant chaque teasing pour ne jamais annoncer une personne déjà traitée.

## 26/12/2026 — VOIX : Onyx REJETÉE, choix « Louis » (Smallest)
- Retour utilisateur sur l'ép. 45 en Onyx : « Je n'aime pas cette voix. Il parle comme si on l'avait pris à la gorge. » (consigne « intense / percutant » + atempo ×1,12 = voix tendue). NE PLUS UTILISER Onyx avec ce ton.
- 8 échantillons envoyés (A Onyx calme, B Azure Marc, C Inworld Mathieu, D Cartesia Etienne, E Soniox Daniel, F xAI Leo, G Smallest Louis, H xAI Cosmo) -> l'utilisateur choisit **G = Smallest « Louis »** : Speko audio_synthesize {voice "louis", constraints.allowedProviders.tts ["smallest"]} (modèle servi lightning_v3.1_pro), SANS instructions, SANS accélération (débit naturel ≈ 1 340 caractères = 75 s brut, pauses gardées).
- (À CONFIRMER par l'utilisateur pour les épisodes suivants — question posée le 26/12.)
- ATTENTION : Louis prononce mal les ANNÉES en lettres (« mille huit cent quatre-vingt-treize » transcrit « 1804 23 ») -> éviter les années à l'oral ou les vérifier ; phrase régénérée à part et recollée (« Quelques années plus tard… »). Le cri en majuscules n'est pas crié : ajouter ~0,7 s de silence après le cri pour laisser la scène respirer.
- Sid (ElevenLabs) via Speko : refusé tant que le compte Speko n'a pas été rechargé une fois (≥ 5 $) ; voix ElevenLabs françaises vues aussi : « Michael » (parisien), « Richie Tekan ».

## DÉCISION UTILISATEUR 27/12/2026 — 1er COMMENTAIRE POSTÉ AUTOMATIQUEMENT À LA PUBLICATION
- « En publiant, mets en même temps le premier commentaire sur TikTok et Instagram. » -> à chaque programmation, joindre le 1er commentaire (pinned_comment de story.json) au post, pour qu'il parte avec la publication.
- INSTAGRAM : Metricool createScheduledPost accepte `firstCommentText` -> le remplir avec le pinned_comment (reprise Metricool le 01/01). Buffer via Zapier N'A PAS de champ « premier commentaire » (vérifié le 27/12) : si un Reel doit encore passer par Buffer, le dire à l'utilisateur.
- TIKTOK : l'API de publication TikTok ne permet pas de poster un commentaire ; Buffer/Zapier n'a pas le champ. Essayer `firstCommentText` dans Metricool à la reprise (01/01) et VÉRIFIER après publication s'il apparaît ; sinon prévenir l'utilisateur que le 1er commentaire TikTok reste à poster à la main.
- Piste pour poster un commentaire Instagram après coup : connecteur Zapier « Instagram for Business » (non connecté au 27/12 ; lien envoyé à l'utilisateur) -> POST /{media-id}/comments.

## 27/12/2026 — ép. 46 « dicaprio46 »
- render_dicaprio46.py = render_tesla45.py (head -n 11561) + bloc : nametag46 (carte de nom barrée + « ??? »), photo46 (photo déchirée en deux qui tombe), nocards46, doors46, chairs46, n_la46, n_home46, n_hall46 ; n_casting/n_boulevard instanciés avec _palm37 redéfini (absent de tesla45). Rendu 2 parties parallèles (0–37, 37–fin) ≈ 8 min + encodage 3 min.
- Voix Louis : un cri en MAJUSCULES commençant par « MAIS » est lu « maïs » -> écrire le cri en minuscules dans le texte envoyé à la voix (ou régénérer la phrase à part et la recoller), garder les majuscules seulement dans words.json / à l'écran.
- Instagram : la file Buffer va jusqu'au 31/12 ; à partir du Reel du 01/01, programmation Metricool (firstCommentText). Prochain Reel = 02/01.

## 28/12/2026 — ép. 47 « aubameyang47 »
- render_aubameyang47.py = render_dicaprio46.py (head -n 11935) + bloc : _H(..., shoot=True) = frappe en boucle cadencée (KT47 = 1,4 s, phase forcée pour la pose « kick ») + shot47() (ballon posé, frappé à u = 0,36, vol en cloche jusqu'au filet qui s'illumine) ; players47() (joueurs blancs qui courent au loin), signs47() (panneaux qui arrivent du fond, x = C ± 520 pour rester dans l'image), suitcase47(), benchx47() (banc vide barré). make_video.sh connaît « aubameyang47 ».
- MÉMOIRE : DEUX rendus en parallèle ont été tués (OOM, ≈ 3,4 Go chacun) -> lancer les deux parties l'une après l'autre (≈ 10 s de calcul par seconde de vidéo).
- Teasing : vérifier la personne AVANT de l'annoncer (Jim Carrey écarté le 28/12 : prises de position anti-vaccins = personne controversée) ; sinon teasing sans nom.
- RETOUR UTILISATEUR 28/12 : voix Louis « trop lente » -> v2 avec atempo ×1,12 (75 s -> 67 s, horodatages words.json divisés par 1,12), validée (« Publi »). Question posée : appliquer ×1,12 à toutes les prochaines vidéos ? (en attente de réponse).
- Prochain Reel Instagram : 03/01/2027 (02/01 = Aubameyang, Metricool #490203131).

## 29/12/2026 — ép. 48 « dion48 »
- render_dion48.py = render_aubameyang47.py (head -n 11935) + bloc : héroïne (skirt=True) avec micro (pose « sing » + mic_), fridge48 (frigo vide qui s'ouvre), bed48 (lit à 4 enfants), kids48 (rangée de 14 enfants), cassette48 (vole vers le producteur), house48 (panneau « HYPOTHÉQUÉE ») + dollar48, abc48, laughs48 ; réutilise n_montreal + snow, n_bedroom, n_record, n_studio, MIR, TH_D/THG (reveal au cri), n_contest, n_arena(gold) + sea. make_video.sh connaît « dion48 ».
- La caméra suit l'héroïne (_follow) : placer les objets en coordonnées écran en tenant compte du zoom (ils sortent vite à droite) ; dessiner le héros AVANT un objet qui doit passer devant lui.
- Voix Louis : la transcription a entendu « 20 100 » pour « vingt-cinq » -> phrase régénérée à part, transcrite (OK) et recollée par l'énergie du signal ; words.json construit à partir du texte attendu (alignement difflib + horodatages Speko), ponctuation isolée (« ? », « : ») recollée au mot précédent pour les sous-titres.
- Plafond Metricool de décembre : TikTok via Buffer jusqu'au 31/12 ; Instagram Metricool : 01/01 DiCaprio, 02/01 Aubameyang, 03/01 Dion (#491733461) -> prochain Reel = 04/01.

## DÉCISION UTILISATEUR 30/12/2026 — LÉGENDES AFRICAINES + TOUS LES CONTINENTS (choix des sujets)
- « Il faut prendre les légendes africaines, ceux qui ont vraiment réussi mais dans la souffrance… du contenu africain aussi. Et les Asiatiques, les Américains, d'autres encore. »
- -> Pour « ILS ONT FAILLI ABANDONNER » : faire tourner les origines. Mettre RÉGULIÈREMENT (viser au moins 2 épisodes par semaine) une LÉGENDE AFRICAINE (ou de la diaspora africaine) au parcours de vraie souffrance (pauvreté, exil, rejet, chômage, petits boulots…) -> réussite ; le reste de la semaine : Asiatiques, Américains, Européens, Latino-Américains… Ne jamais enchaîner trop d'épisodes du même continent.
- Domaines ouverts : business, musique, cinéma, sport (1 football par semaine toujours), science… Toujours des noms TRÈS connus du public (décision du 27/11) et CONFORMITE.md (pas de politicien, pas de personne controversée, faits vérifiés, souffrance racontée sans détail de santé ni de violence).
- Pistes africaines à VÉRIFIER le jour même (jamais traitées) : Francis Ngannou (mines de sable au Cameroun, traversée vers l'Europe, sans-abri à Paris -> champion du monde poids lourds ; ne pas évoquer de détails violents de la traversée), Angélique Kidjo, Lupita Nyong'o, Joel Embiid, Pascal Siakam, Trevor Noah, Aliko Dangote (vérifier qu'il n'y a pas de controverse). Exclus : politiciens (George Weah, Youssou N'Dour ministre), personnes en litige/controversées (vérifier à chaque fois).
- Déjà traités (ne pas refaire) : Drogba, Mané, Salah, Mahrez, Guirassy, Kanté, Mendy, Lookman, Keïta, Bounou, Koulibaly, Pépé, Semenyo, Ounahi, Mbeumo, En-Nesyri, Awoniyi, Olajuwon, Kipchoge, Osimhen, Aubameyang… (voir HISTORIQUE.md).
- Ép. 50 (31/12, teasing « une légende que personne n'a vue venir ») : de préférence une légende AFRICAINE (piste n°1 : Francis Ngannou, à vérifier).

## 30/12/2026 — ép. 49 « bezos49 » (Jeff Bezos)
- v1 Jack Ma (render_ma49.py) REFUSÉE : « on a déjà fait une fois » (il était dans la compilation du 26/10) -> vérifier aussi la compilation du 26/10 et les récaps avant de choisir quelqu'un.
- render_bezos49.py = render_dion48.py (head -n 11935) + bloc : investors49, books49, parcel49 / tower49 (colis génériques), gauge49, journal49, crash49, podium49 ; render_ma49.py a door49 (porte construite brique par brique), queue49 (file de candidats), exam49, friends49, screens49, chart49 réutilisables.
- Voix Louis : « quatre-vingt-dix pour cent » transcrit « 4,90 % » -> formulation sans chiffre régénérée et recollée. Les foules de MAN/PIC (17–24 pictogrammes) ralentissent le rendu (~25 s par seconde de vidéo).
- Instagram : Metricool 04/01 Bezos (#493914679) -> prochain Reel = 05/01.

## 31/12/2026 — ép. 50 « siakam50 » (Pascal Siakam)
- Ngannou ÉCARTÉ (accident mortel rapporté par ESPN 2025 + accusations d'altercations 11/2025) -> toujours chercher « <nom> controversy <année> » avant d'écrire.
- render_siakam50.py = render_bezos49.py (head -n 11935) + bloc : n_seminary(gold, dark), LAG50 = n_lagos() construit avec _palm = _palm37 (sinon erreur de signature), brothers50, plane50, star50, shots50 ; _H avec shot/dribble recopié de l'ép. 42 (le _H de l'ép. 42 est écrasé plus loin). make_video.sh connaît « siakam50 ». Rendu complet ≈ 13 min + encodage ≈ 3 min.
- PIÈGE build_timing : les marks sont comparées SANS casse ni ponctuation -> « commence. » 1 = « on commence » de l'abonnement ; « basket, » 1 = le 1er « basket ». Toujours compter les occurrences de la forme nue du mot.
- TikTok du 01/01/2027 : reprise METRICOOL (plafond remis à zéro) avec firstCommentText à tester (voir 27/12). Instagram : prochain Reel = 06/01/2027.

## 01/01/2027 — ép. 51 « davis51 » (Viola Davis)
- Pelé ÉCARTÉ : ancien ministre des Sports du Brésil (1995–1998) = politicien (CONFORMITE.md). Toujours vérifier les fonctions politiques passées, pas seulement les polémiques.
- render_davis51.py = render_dion48.py (head -n 12284, sans le main de l'ép. 48) + bloc ép. 51 : trash51, rats51, planks51, roles51, phone51, bubble51 (bulle dessinée APRÈS topsh pour ne pas être coupée par le zoom caméra), trophies51 (x = 225 + 210·i, y = 1560, s = 0,72 pour rester dans l'image). make_video.sh connaît « davis51 ». Rendu complet ≈ 8 min + encodage ≈ 2 min.
- Les objets dessinés AVANT topsh() sont zoomés / décalés par la caméra qui suit l'héroïne : les placer près d'elle (sinon coupés au bord gauche).
- Metricool TikTok : reprise le 01/01 (plafond gratuit de 20 posts / mois remis à zéro) ; TikTok + Reel = 2 posts par jour -> plafond atteint vers le 10/01 : prévoir Buffer pour TikTok ensuite (voir « BUFFER »).
- Instagram : Metricool 06/01 Davis (#497523993) -> prochain Reel = 07/01/2027. TikTok du 01/01 via Metricool (#497523972) avec firstCommentText : vérifier le 02/01 si le 1er commentaire est bien apparu sur TikTok.

## 02/01/2027 — ép. 52 « dimaria52 » (Ángel Di María)
- Messi ÉCARTÉ (polémique politique 2026) et Modrić (poursuites pour faux témoignage) : toujours chercher « <nom> controversy 2026 » avant d'annoncer ou d'écrire.
- render_dimaria52.py = render_aubameyang47.py (head -n 12013 : garde _H avec shoot, shot47, players47, suitcase47, benchx47) + bloc ép. 52 : coal52 (charbonnière qui fume), sack52/sacks52/shoulder_sack, giants52 (grands pictogrammes blancs), balls52, medal52, duo52. make_video.sh connaît « dimaria52 ». Rendu complet ≈ 13 min + encodage ≈ 3 min.
- Les objets dessinés avant topsh() sont poussés vers la droite par le zoom : garder leur centre à x ≤ C + 230 et y ≤ 1450.
- Voix Louis : préparer voix.mp3 + words.json avec un script d'alignement (texte attendu + horodatages Speko via difflib, +0,6 s de silence après le cri, atempo ×1,12).
- Instagram : Metricool 07/01 Di María (#499195244) -> prochain Reel = 08/01/2027.
