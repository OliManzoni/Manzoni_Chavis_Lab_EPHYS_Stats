# Point du projet — suite d’électrophysiologie

Mis à jour le 8 décembre 2026. Dernière version archivée : 2.2.0, publiée le 8 décembre 2026 ([DOI 10.5281/zenodo.24983272](https://doi.org/10.5281/zenodo.24983272)) : quatrième série ci-dessous (pharmacologie, enregistrements réels en cellule entière, espagnol et italien). Dans cette archive, `CITATION.cff` indique encore la version 2.1.0 (mise à jour arrivée juste après la publication) ; le code est bien celui de la 2.2.0. Version 2.1.0 (7 décembre 2026, [DOI 10.5281/zenodo.24930271](https://doi.org/10.5281/zenodo.24930271)) : trois premières séries. Version précédente : 2.0.0 ([DOI 10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027)).

## Objectif

Fournir aux membres du laboratoire et aux étudiants une application Streamlit unique pour analyser les enregistrements d’électrophysiologie (plasticité fEPSP et en cellule entière, excitabilité intrinsèque, événements spontanés AMPA/GABA), regrouper les résultats et les comparer avec des statistiques adaptées aux unités biologiques, avec des figures et paramètres exportables.

## Modules

| Page | Fichier | Entrées | Sorties principales |
| --- | --- | --- | --- |
| Plasticité fEPSP | `1_📊_LTP_LTD.py` | 2 ABF (baseline, post avec CNQX) | pente 20–80 %, amplitude, charge, volée de fibres ; normalisation, bins, CSV par sweep |
| Plasticité EPSC en cellule entière | `8_🔬_Whole_Cell_EPSC_Plasticity.py` | 2 ABF voltage-clamp (baseline, post) | amplitude, charge, PPR, Rs, Rm, Ihold par sweep ; résumé par cellule |
| Pharmacologie fEPSP / cellule entière | `10_💊_Pharmacology_fEPSP.py`, `9_💊_Pharmacology_WC.py` | 1 ou plusieurs ABF (baseline, application(s), lavage) | effet à l’état stable par concentration (% baseline), variation de Ihold, ajustement de Hill (EC50/IC50) ; résumé par cellule et par concentration |
| Excitabilité | `2_⚡_Spike_Analysis.py` | 1 ABF current-clamp | Vrest, Rin, τm, rhéobase, propriétés du PA, courbes f-I / I-V |
| sEPSC AMPA / sIPSC GABA | `3_…`, `4_…` | 1 ABF (tous les sweeps, 1er canal) | événements retenus, fréquence, amplitude, cinétique, charge |
| Lots | `5_📦_Batch_Analysis.py` | plusieurs ABF, ou paires baseline/post pour la plasticité | résumé par cellule, détails, journal, ZIP |
| Courbes de population | `6_📈_Averaged_Curves.py` | CSV `_Sweeps` d’excitabilité ou de plasticité | courbes f-I / I-V et cinétiques normalisées ; moyennes par cellule puis animal, SEM ou IC 95 % |
| Statistiques | `7_⚖️_Statistical_Comparison.py` | CSV longs ou groupes de fichiers | contrastes, tailles d’effet, IC, corrections, modèle mixte, diagnostics |

Les calculs sont séparés de l’interface ; `ephys_i18n.py` et `i18n/` gèrent l’espagnol et l’italien : `ephys_analysis.py` (excitabilité, événements), `ephys_plasticity.py` (fEPSP, cellule entière, moyennes de population), `plasticity_pages.py` (interfaces de lots et de population pour la plasticité), `ephys_pharmacology.py` et `pharmacology_pages.py` (pharmacologie), `ephys_stats.py` (statistiques), `ephys_io.py` (lecture des tables, archives).

## Changements de cette version

**Quatrième série (8 décembre) : pharmacologie, et essai sur une LTD en cellule entière**

Enregistrement réel du 30 novembre 2026 : baseline de 20 min (test pulse de −2 mV, paires de pulses à 50 ms), tétanos à 10 Hz pendant 60 s, faux départ d’un second tétanos, post de 53 min.

- **Canaux mal étiquetés** : le courant était enregistré sur un canal nommé « Vm_Scaled » en mV, et le potentiel sur un canal en pA. La page refusait le fichier. Le canal du courant est maintenant reconnu comme celui qui ne suit pas la commande, et son unité peut être forcée (cochée d’office dans ce cas, avec un avertissement). La commande est lue sur le convertisseur qui varie.
- **Stimulation arrêtée** : plus aucun artefact de stimulation à partir du sweep 96 du post (37 min sans stimulation). Sur tout le fichier, l’amplitude tardive tombait à 2 %. Les sweeps non stimulés sont détectés et la sélection post s’arrête avant eux.
- **Fenêtres** : l’artefact de stimulation est détecté sur la baseline (265,7 et 315,7 ms ici) et confirmé sur des sweeps individuels (sur la trace moyenne, le début rapide d’un EPSC pouvait passer pour un artefact) ; les fenêtres zéro, pic et second pic, et le PPR, en découlent. Sans commande enregistrée, les deux bords du test pulse sont reconnus et ignorés.
- **Durée d’induction** préremplie d’après les heures des fichiers (16,4 min ici) ; vue sweep par sweep dans l’onglet Inspection.
- **Résultat** : EPSC de 137 pA en fin de baseline ; environ 50 % de la baseline entre 16 et 28 min après l’induction (charge 49 %), PPR inchangé (1,45 → 1,51), Rs de 10,2 à 11,7 MΩ (+15 %).
- **Événements spontanés** : une baseline fEPSP chargée sur la page sEPSC donnait une « détection réussie » de 335 artefacts de stimulation. Un fichier évoqué est maintenant signalé (artefact au même moment dans chaque sweep ; les unités ne sont pas utilisées, car souvent mal étiquetées) ; sur les 20 fichiers disponibles, le classement évoqué / spontané est correct. La trace sEPSC s’affiche même si la détection échoue.
- **Nouvelles pages de pharmacologie** (fEPSP et cellule entière) : application unique avec ou sans lavage, ou doses cumulées croissantes ; un ou plusieurs fichiers mis bout à bout ; effet à l’état stable, variation de Ihold, ajustement de Hill. Contrôle : sur la paire fEPSP A traitée comme une application (avec la référence CNQX et l’arrivée proposée), la charge tardive vaut 73 %, comme sur la page LTP/LTD (74 %).
- **Espagnol et italien** : l’interface et la documentation (README, guides, onglets « Méthodes ») sont disponibles en espagnol et en italien, en plus du français et de l’anglais. Les pages prennent leur branche anglaise et `ephys_i18n.py` traduit les textes affichés à partir des catalogues `i18n/es.json` et `i18n/it.json` (environ 620 textes, gabarits compris pour les messages chiffrés) ; un texte absent reste en anglais. Les choix des menus sont comparés par position et non plus par leur texte, pour que la logique des pages ne dépende pas de la langue. Les noms de colonnes des exports restent en anglais.


**Troisième série (7 décembre) : essai sur des enregistrements réels du laboratoire**

Quatorze fichiers ont été passés dans la suite : quatre paires fEPSP baseline/post (LTD, avec CNQX en fin d'enregistrement), un enregistrement fEPSP isolé, une courbe I-V en current-clamp, trois enregistrements de sEPSC AMPA et un d'IPSC (180 s, deux canaux). Les données ne sont pas incluses dans le dépôt.

- **Bug corrigé, détecteur GABA** : la corrélation (`mode='same'`) culminait une demi-longueur de gabarit, soit 15 ms, après le début de l'événement. Aucun recalage n'était fait, contrairement à l'AMPA, donc l'amplitude, le temps de montée et la charge étaient lus sur la décroissance. Sur l'enregistrement réel, les marqueurs tombaient à côté des IPSC. La corrélation est maintenant recalée, et le pic est cherché dans les 10 ms qui suivent le début. Un test de non-régression échoue sur l'ancien code.
- **GABA, réglages par défaut** : z-score robuste, seuil 3, amplitude ≥ 10 pA, montée ≤ 5 ms, durée équivalente ≤ 50 ms. Avec les anciens réglages (z-score classique, filtres de 1,5 et 4 ms en mode entrant), l'enregistrement réel ne donnait qu'un événement. Avec les nouveaux, il en donne environ 875 (4,9 Hz), d'aspect plausible à l'inspection.
- **Excitabilité** : la fenêtre d'injection est lue dans le protocole. Sur la courbe I-V réelle, l'échelon commence à 111,7 ms (période de maintien pClamp de 1/64 du sweep). Avec la fenêtre 100–600 ms, τm valait 14,8 ms au lieu de 3,1 ms ; Rin et le nombre de PA ne changeaient presque pas. En lot, la fenêtre est lue dans chaque fichier, et celle utilisée figure dans le résumé.
- **fEPSP, défaut de sélection** : la fin par défaut des sweeps post incluait l'arrivée du CNQX, ce qui faisait chuter la fenêtre tardive (charge à 37 % au lieu de 72 % sur la paire A). L'arrivée du CNQX est maintenant détectée et la fin des sweeps post est proposée avec une marge de 15 sweeps, sur la page comme en lot. Sur les quatre paires, la détection tombe à quelques sweeps de l'inspection visuelle.
- **fEPSP, pente** : sur ces petits fEPSP (0,1 à 0,4 mV, montée de 1 à 1,5 ms à 10 kHz, juste après l'artefact), la pente repérée sweep par sweep était très instable. Elle est maintenant ajustée dans une fenêtre fixe, repérée sur la réponse moyenne de baseline. Même ainsi, son CV de baseline reste de 15 à 57 %, contre 4 à 17 % pour la charge et 6 à 10 % pour l'amplitude, ce qui conforte le choix de la charge comme mesure principale. L'application affiche ces CV et signale une mesure trop variable.
- **fEPSP, durée d'induction** : elle est préremplie à partir des heures de début des fichiers (9,9 à 10,0 min sur les quatre paires, pour 10 min prévues). L'intervalle entre sweeps est lu dans le fichier.
- **Résultats obtenus** : charge tardive (35 à 45 min) de 74 %, 72 %, 71 % et 100 % de la baseline pour les paires A à D. Le traitement par lots des quatre paires donne les mêmes valeurs que l'analyse fichier par fichier.
- **AMPA** : 1,8 à 1,9 Hz sur les trois enregistrements, avec des amplitudes médianes de 13 à 15 pA. Quelques événements visibles de 8 à 10 pA sont manqués avec le seuil d'amplitude de 10 pA, un choix conservateur à garder en tête sur les enregistrements bruités.

**Deuxième série (7 décembre)**
- fEPSP : ajout de la pente initiale 20–80 % (régression sur la phase montante, en remontant depuis le pic) ; la charge reste la mesure principale, affichée en premier ; polarité au choix, volée de fibres en option mesurée sur la trace brute, zoom vertical adapté à l’amplitude du signal, messages bilingues. Le calcul est désormais dans `ephys_plasticity.py` et partagé avec le traitement par lots.
- Événements spontanés : analyse de tous les sweeps (concaténés, marges de 20 ms aux jonctions), dans les pages et en lot ; option « Premier seulement ».
- Courbes de population pour les cinétiques de plasticité (moyenne par cellule puis par animal).
- Traitement par lots des paires baseline/post, fEPSP et cellule entière.
- Tests automatiques sur GitHub (Actions, Python 3.10 et 3.12) ; remplacement de `use_container_width`, Streamlit ≥ 1.50 requis.
- La charge reste la mesure principale du fEPSP. Les sweeps baseline et post sélectionnés sont désormais ceux qui sont analysés (et plus seulement inspectés), ce qui permet d’exclure un wash-in ; le temps suit le numéro réel des sweeps.
- Messages restants traduits dans les pages AMPA, GABA et excitabilité.
- Ajout de `CITATION.cff` (auteur : Olivier J. Manzoni, version 2.1.0, DOI concept) ; suppression de l’ancienne application autonome `app_biophysique.py`.

**Première série (6 décembre)**

**Statistiques**
- Correction d’une incompatibilité avec statsmodels 0.15 qui empêchait tout modèle mixte d’aboutir (attribut `design_info` supprimé). Les contrastes sont désormais construits à partir des noms de termes, identiques en 0.14 et 0.15 ; `requirements.txt` limite statsmodels à `<0.16`.
- Bootstrap paramétrique (bootstrap-t) pour le modèle mixte, proposé par défaut (999 ou 1999 tirages, graine fixe). Les p-valeurs et IC de Wald restent exportés (`*_wald`).
- Quand l’optimiseur L-BFGS échoue sur une variance aléatoire nulle (fréquent avec peu d’animaux), l’ajustement est relancé avec des optimiseurs sans dérivées au lieu d’échouer.

**Nouveau module : plasticité des EPSC en cellule entière** (voir le README et l’onglet « Méthodes » de la page).

**Excitabilité**
- Fenêtre d’injection réglable (100–600 ms par défaut), avec un avertissement si le protocole du fichier diffère ; le traitement par lots calcule la durée et la fréquence à partir de cette fenêtre.
- Seuil du bloc de dépolarisation réglable (−45 mV par défaut).
- Constante de temps par ajustement mono-exponentiel (`Tau_fit_ms`), ajoutée à côté de la mesure historique à 63 % (`Tau_ms`).
- Liens de citation corrigés (le lien GitHub pointait vers la page d’accueil de GitHub) et sous-titre de la page corrigé.

**Événements spontanés**
- AMPA : la fréquence de coupure du filtre de Bessel est plafonnée à 0,95 × Nyquist dans le calcul lui-même, et pas seulement dans l’interface. Le facteur d’amplitude de la seconde passe (0,75) est documenté et réglable.
- GABA : option de z-score robuste (médiane/MAD), désactivée par défaut.
- Une seule définition du temps de montée 10–90 % pour l’AMPA et le GABA (les deux fonctions étaient équivalentes).

**Divers** : test d’interface réparé (libellé renommé), environnement de développement (`.devcontainer`) qui lance désormais `streamlit_app.py` sans désactiver les protections CORS/XSRF, libellés d’export bilingues.

## Contrôles réalisés

- **84 tests automatisés** réussis (dont, depuis le 8 décembre : toutes les pages en espagnol et en italien, catalogues de traduction, canaux mal étiquetés, détection et perte de la stimulation, reconnaissance d’un fichier évoqué, pharmacologie de bout en bout et ajustement de Hill) avec statsmodels 0.14.6 et 0.15.0, et avec Streamlit 1.50 et 1.68 : accords avec SciPy, appariement, unités indépendantes, familles de comparaisons, modèle mixte imbriqué, bootstrap (reproductibilité, absence d’effet, structure imbriquée avec pente aléatoire), excitabilité sur une cellule passive simulée (τ, Rin, fenêtre lue dans la commande), détecteurs AMPA/GABA, mesures de cellule entière (amplitude, PPR, Rs, Rt, Rm, Ihold, signalement de Rs) exécution complète des pages fEPSP et cellule entière sur des fichiers ABF, pente 20–80 % (rampe linéaire connue, volée de fibres, polarité positive, bruit, échantillonnage à 2 kHz), analyse multi-sweeps (même nombre d’événements et même fréquence qu’un enregistrement continu), lots de plasticité et moyennes de population (pondération égale des animaux).
- **Non-régression** : sur un enregistrement simulé de 20 s contenant 150 événements, les sorties AMPA et GABA avec les réglages par défaut sont identiques à celles de la version 2.0.0, avec et sans ligne de base dynamique. Les 27 sorties de l’analyse d’excitabilité sont identiques sur une cellule simulée de 9 sweeps.
- **Calibration du modèle mixte** : 150 jeux de données simulés sans effet (3 animaux par groupe, 4 mesures par animal). Faux positifs au seuil de 5 % : 12,7 % avec Wald, 4,7 % avec le bootstrap paramétrique (99 tirages par jeu de données).

Ces contrôles reposent sur des données simulées. La page en cellule entière a depuis été essayée sur un enregistrement réel (voir la quatrième série) ; les pages de pharmacologie n’ont pas encore été essayées sur une vraie application de molécule.

## Limites connues

- Les pages de plasticité attendent deux fichiers (baseline, post). Les pages de pharmacologie acceptent un enregistrement unique ou plusieurs fichiers.
- Pharmacologie : les concentrations doivent être strictement croissantes ; l’effet de chaque dose est mesuré sur la fin de son palier, sans correction d’une éventuelle dérive.
- Le détecteur AMPA cherche le vrai pic dans ±10 ms autour du maximum de corrélation : deux événements très rapprochés peuvent être fusionnés.

- Les détecteurs spontanés traitent le premier canal ; l’intervalle réel entre sweeps n’est pas connu, d’où les intervalles inter-événements laissés vides aux jonctions.
- Le modèle mixte est gaussien, avec une condition catégorielle et éventuellement un facteur numérique linéaire ; les modèles généralisés, les effets croisés et les plans factoriels arbitraires ne sont pas couverts. Le bootstrap prend de quelques secondes à une ou deux minutes par mesure.
- Plasticité en cellule entière : le PPR n’est pas corrigé de la queue du premier EPSC ; Rs est estimée au pic du transitoire capacitif et dépend donc du filtrage et de l’échantillonnage.
- fEPSP : la pente suppose une phase montante franche ; elle est laissée vide (et signalée) sur les sweeps sans réponse claire. En lot, la référence CNQX est fixée aux N derniers sweeps de chaque fichier post.

## Prochaines étapes possibles

- Comparaison des mesures en cellule entière avec une mesure manuelle (Clampfit) sur quelques cellules.
- Essai des pages de pharmacologie sur une vraie application (unique, puis doses cumulées).
- Prise en charge des enregistrements de plasticité contenus dans un seul fichier.
