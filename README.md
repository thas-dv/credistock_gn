# Mindset 24 Coach — prototype

Coach de poche lié à la chaîne Mindset 24 (TikTok / Instagram) : la personne choisit son rêve (football ou business), répond à 5 questions et reçoit un plan.

## Ce que fait le prototype
- Questionnaire : âge, niveau, temps par jour, matériel, objectif à 3 mois (exemples propres à chaque domaine).
- « Comprendre le milieu » : étapes, ce qui fait la différence, alertes (faux agents, argent facile).
- « Ma semaine » : programme lundi → dimanche adapté au profil (moins de 16 ans : pas de charges).
- Mission du jour + bouton « J'ai fait ma mission » + série de jours + grille de 28 jours.
- « Ils ont failli abandonner » : histoires de la série.
- « Mon coach » : réponses intégrées (fonctionnent sans connexion à une IA), et IA Claude quand la page est ouverte dans Claude.
- Code de sauvegarde pour changer de téléphone.

## Fichier
`index.html` : une seule page (HTML + CSS + JS, aucune dépendance sauf Google Fonts). On peut l'ouvrir directement dans un navigateur.

## Pour la version publique (à faire)
1. Hébergement (ex. Vercel, Netlify, GitHub Pages) + nom de domaine.
2. Comptes utilisateurs (téléphone ou e-mail) et base de données (ex. Supabase / Firebase) pour la progression.
3. Coach IA côté serveur : une petite API qui appelle l'API Claude avec une clé du projet (jamais dans le navigateur), avec les mêmes règles de sécurité que `RULES` dans le code, et une limite de questions par jour.
4. Plus de domaines (musique, études, autres sports…), animations d'exercices.

## Règles à garder
Pas de conseil médical, pas de promesse de contrat, de carrière ou d'argent, alertes contre les arnaques, protection des mineurs.

## Mode test
`TEST_MODE = true` (en haut du script) affiche une barre pour simuler les jours (jour précédent / suivant / +7 jours / retour à aujourd'hui / tout effacer). En production : `TEST_MODE = false`, le programme suit le vrai calendrier, un jour à la fois.
Le programme avance par cycles de 4 semaines (foot : bases → volume +20 % → intensité → tests ; business : offre → premiers clients → améliorer → bilan).

## Animations des gestes
Chaque action du programme est illustrée par une animation SVG de la silhouette lumineuse Mindset 24 (bibliothèque `ANIM` : échauffement, sprint, départ, slalom, contrôle orienté, passes contre un mur, footing, gainage, montées de genoux, jonglage, petit match, étirements, respiration, repos, carnet ; business : offre, parler aux clients, calcul du prix, vente, publier, avis, bilan, objectif). `animFor(texte, domaine)` choisit l'animation d'après les mots de l'action (fonctionne aussi pour les semaines générées par l'IA et les réponses du coach).

## Version « livre du coach » (08/12/2026)
- `EXO` : 30 exercices de foot (catégorie, consignes, répétitions par niveau, erreur fréquente, animation). `SMALL` : remplaçants pour s'entraîner à la maison.
- `FOOT_WEEK` : semaine type (technique, vitesse & appuis, physique, passe & frappe, endurance, match, repos & bilan), adaptée au temps (20/45/90 min), au niveau et au lieu ; cycle de 4 semaines (bases, volume, intensité, tests).
- `BIZ_WEEKS` : parcours de 4 semaines « monter son petit business » (idée → valider → chiffres & vente → se faire connaître & fidéliser), une action par jour avec « pourquoi ».
- `LIVRE` : 8 chapitres foot + 8 chapitres business, chaque section illustrée (animations, exemples, cases « à faire »).
- Onglet foot « Exercices & tests » (bibliothèque filtrable + 4 tests suivis dans le temps) ; onglet business « Calculateur » (marge, bénéfice, seuil de rentabilité).
