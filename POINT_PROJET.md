# Point du projet — suite d’électrophysiologie

Mis à jour le 7 décembre 2026. Dernière version archivée : 2.0.0 ([DOI 10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027)). Les changements décrits plus bas seront archivés dans la prochaine version.

## Objectif

Fournir aux membres du laboratoire et aux étudiants une application Streamlit unique pour analyser les enregistrements d’électrophysiologie (plasticité fEPSP et en cellule entière, excitabilité intrinsèque, événements spontanés AMPA/GABA), regrouper les résultats et les comparer avec des statistiques adaptées aux unités biologiques, avec des figures et paramètres exportables.

## Modules

| Page | Fichier | Entrées | Sorties principales |
| --- | --- | --- | --- |
| Plasticité fEPSP | `1_📊_LTP_LTD.py` | 2 ABF (baseline, post avec CNQX) | pente 20–80 %, amplitude, charge, volée de fibres ; normalisation, bins, CSV par sweep |
| Plasticité EPSC en cellule entière | `8_🔬_Whole_Cell_EPSC_Plasticity.py` | 2 ABF voltage-clamp (baseline, post) | amplitude, charge, PPR, Rs, Rm, Ihold par sweep ; résumé par cellule |
| Excitabilité | `2_⚡_Spike_Analysis.py` | 1 ABF current-clamp | Vrest, Rin, τm, rhéobase, propriétés du PA, courbes f-I / I-V |
| sEPSC AMPA / sIPSC GABA | `3_…`, `4_…` | 1 ABF (tous les sweeps, 1er canal) | événements retenus, fréquence, amplitude, cinétique, charge |
| Lots | `5_📦_Batch_Analysis.py` | plusieurs ABF, ou paires baseline/post pour la plasticité | résumé par cellule, détails, journal, ZIP |
| Courbes de population | `6_📈_Averaged_Curves.py` | CSV `_Sweeps` d’excitabilité ou de plasticité | courbes f-I / I-V et cinétiques normalisées ; moyennes par cellule puis animal, SEM ou IC 95 % |
| Statistiques | `7_⚖️_Statistical_Comparison.py` | CSV longs ou groupes de fichiers | contrastes, tailles d’effet, IC, corrections, modèle mixte, diagnostics |

Les calculs sont séparés de l’interface : `ephys_analysis.py` (excitabilité, événements), `ephys_plasticity.py` (fEPSP, cellule entière, moyennes de population), `plasticity_pages.py` (interfaces de lots et de population pour la plasticité), `ephys_stats.py` (statistiques), `ephys_io.py` (lecture des tables, archives).

## Changements de cette version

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

- **43 tests automatisés** réussis avec statsmodels 0.14.6 et 0.15.0, et avec Streamlit 1.50 et 1.68 : accords avec SciPy, appariement, unités indépendantes, familles de comparaisons, modèle mixte imbriqué, bootstrap (reproductibilité, absence d’effet, structure imbriquée avec pente aléatoire), excitabilité sur une cellule passive simulée (τ, Rin, fenêtre lue dans la commande), détecteurs AMPA/GABA, mesures de cellule entière (amplitude, PPR, Rs, Rt, Rm, Ihold, signalement de Rs) exécution complète des pages fEPSP et cellule entière sur des fichiers ABF, pente 20–80 % (rampe linéaire connue, volée de fibres, polarité positive, bruit, échantillonnage à 2 kHz), analyse multi-sweeps (même nombre d’événements et même fréquence qu’un enregistrement continu), lots de plasticité et moyennes de population (pondération égale des animaux).
- **Non-régression** : sur un enregistrement simulé de 20 s contenant 150 événements, les sorties AMPA et GABA avec les réglages par défaut sont identiques à celles de la version 2.0.0, avec et sans ligne de base dynamique. Les 27 sorties de l’analyse d’excitabilité sont identiques sur une cellule simulée de 9 sweeps.
- **Calibration du modèle mixte** : 150 jeux de données simulés sans effet (3 animaux par groupe, 4 mesures par animal). Faux positifs au seuil de 5 % : 12,7 % avec Wald, 4,7 % avec le bootstrap paramétrique (99 tirages par jeu de données).

Ces contrôles reposent sur des données simulées et ne remplacent pas une vérification sur des enregistrements réels du laboratoire, en particulier pour la nouvelle page en cellule entière (valeurs de Rs selon le filtrage et la fréquence d’échantillonnage du montage).

## Limites connues

- Les détecteurs spontanés traitent le premier canal ; l’intervalle réel entre sweeps n’est pas connu, d’où les intervalles inter-événements laissés vides aux jonctions.
- Le modèle mixte est gaussien, avec une condition catégorielle et éventuellement un facteur numérique linéaire ; les modèles généralisés, les effets croisés et les plans factoriels arbitraires ne sont pas couverts. Le bootstrap prend de quelques secondes à une ou deux minutes par mesure.
- Plasticité en cellule entière : le PPR n’est pas corrigé de la queue du premier EPSC ; Rs est estimée au pic du transitoire capacitif et dépend donc du filtrage et de l’échantillonnage.
- fEPSP : la pente suppose une phase montante franche ; elle est laissée vide (et signalée) sur les sweeps sans réponse claire. En lot, la référence CNQX est fixée aux N derniers sweeps de chaque fichier post.

## Prochaines étapes possibles

- Vérification sur des enregistrements réels du laboratoire : page cellule entière, et comparaison de la pente fEPSP avec une mesure manuelle (Clampfit) sur quelques cellules ; puis publication d’une version 2.1.0 sur Zenodo.
