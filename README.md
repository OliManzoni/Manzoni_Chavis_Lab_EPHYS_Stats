# Suite d’analyse électrophysiologique | Electrophysiology Analysis Suite

**Chavis-Manzoni Lab** — Application Streamlit pour l’analyse des enregistrements électrophysiologiques, l’enseignement et la préparation des résultats. L’interface est bilingue ; un guide débutant en français et en anglais est intégré au début de chaque outil.

This Streamlit application brings together electrophysiology analyses for laboratory use, teaching, and reproducible result export. The interface is bilingual, and every tool starts with a beginner guide in French and English.

**Archive Zenodo / Zenodo archive**: version 2.0.0 — [DOI de version / version DOI 10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027) · [DOI concept 10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815), qui renvoie vers la dernière version publiée / which resolves to the latest published version.

## Français

### Modules

- **Plasticité fEPSP (LTP/LTD)** : mesures baseline/post-induction avec soustraction CNQX ; charge (mesure principale), amplitude et pente initiale 20–80 %, volée de fibres en option, polarité au choix, normalisation, bins temporels, mesures brutes par sweep et figures.
- **Plasticité des EPSC en cellule entière** : EPSC évoqués en voltage-clamp, sans soustraction CNQX ; amplitude, charge, rapport de paires de pulses, suivi de la résistance d’accès (Rs), de la résistance membranaire et du courant de maintien à partir du test pulse, contrôle de qualité de Rs et résumé par cellule prêt pour les statistiques.
- **Potentiels d’action et excitabilité** : propriétés intrinsèques (dont constante de temps par ajustement exponentiel), mesures par sweep et courbes f-I / I-V ; fenêtre d’injection réglable et vérifiée par rapport au protocole du fichier.
- **Événements spontanés AMPA et GABA** : détection sur l’ensemble des sweeps, amplitude, cinétique, charge, événements retenus et résumé par cellule.
- **Analyse par lots** : traitement de plusieurs fichiers ABF pour les potentiels d’action, AMPA ou GABA, et de paires baseline/post pour la plasticité (fEPSP et cellule entière), avec journal des erreurs et export groupé.
- **Courbes de population** : courbes f-I / I-V et cinétiques de plasticité normalisées ; moyenne par cellule puis, au besoin, par animal ; courbes individuelles et barres SEM ou IC à 95 %.
- **Statistiques** : Welch, Mann–Whitney, t apparié, Wilcoxon et modèles linéaires mixtes avec inférence par bootstrap paramétrique, tailles d’effet, intervalles, correction des comparaisons multiples et diagnostics.

### Installation et démarrage

Depuis la racine du dépôt, dans un environnement Python dédié (Python 3.10 ou plus récent) :

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Pour exécuter les contrôles automatisés :

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

Les mêmes tests s’exécutent automatiquement sur GitHub à chaque modification (onglet *Actions*).

### Données et identifiants

Les pages d’analyse lisent les fichiers Axon `.abf`. Renseigner **Condition**, **Animal_ID** et **Cell_ID** pour garder les identifiants biologiques dans les exports et relier correctement les mesures répétées.

L’analyse spontanée traite le premier canal et attend un courant en pA. Par défaut, tous les sweeps sont analysés : chacun est centré sur sa médiane puis mis bout à bout ; les événements à moins de 20 ms d’une jonction sont écartés, l’intervalle inter-événements qui chevauche une jonction est laissé vide et la durée servant au calcul de la fréquence exclut ces marges. Un fichier à un seul sweep donne exactement les mêmes résultats qu’auparavant ; l’option « Premier seulement » reproduit l’ancien comportement. Pour le GABA, un z-score robuste (médiane/MAD, comme pour l’AMPA) est proposé en option ; le réglage par défaut conserve le z-score classique historique. Pour l’AMPA, le facteur d’amplitude de la seconde passe (0,75 par défaut) est réglable.

L’analyse d’excitabilité attend une tension en mV et un courant de commande en pA ou nA. La fenêtre d’injection vaut 100–600 ms par défaut ; elle est réglable, et l’application signale lorsque le protocole enregistré dans le fichier ne correspond pas à la fenêtre choisie. Le seuil du bloc de dépolarisation (−45 mV par défaut) est également réglable. La constante de temps membranaire est fournie selon deux méthodes : temps pour atteindre 63 % (`Tau_ms`, historique) et ajustement mono-exponentiel (`Tau_fit_ms`). Les courbes de population acceptent les fichiers `_Sweeps.csv` issus de cette analyse ; l’unité du courant est convertie en pA avant regroupement.

La page fEPSP mesure, après soustraction de la trace CNQX moyenne, la pente initiale par régression sur la phase montante entre 20 et 80 % du pic, en remontant depuis le pic : un artefact ou une volée de fibres revenus à la ligne de base avant la réponse n’entrent pas dans le calcul. Les valeurs sont positives quelle que soit la polarité. La volée de fibres, supprimée par la soustraction CNQX, est mesurée en option sur la trace brute. La charge (aire) reste la mesure principale, affichée en premier ; amplitude et aire sont calculées comme avant.

La plasticité en cellule entière lit un fichier baseline et un fichier post-induction en voltage-clamp (pA ou nA). Le test pulse est détecté dans la commande lorsque le fichier la contient ; sinon, ses bornes et son amplitude se saisissent à la main. L’export `_Summary.csv` contient une ligne par cellule (amplitude et charge tardives en % de la baseline, PPR, Rs, Rm, Ihold, stabilité de Rs) et se charge directement dans la page statistique.

La page statistique accepte une table longue ou plusieurs fichiers de groupes. Elle distingue l’unité expérimentale indépendante des mesures répétées, aligne les paires sur leur identifiant et signale les lignes manquantes. Le modèle mixte est gaussien : condition catégorielle et, en option, facteur numérique linéaire, interaction, pente aléatoire et niveau imbriqué. Son inférence repose par défaut sur un bootstrap paramétrique (bootstrap-t, 999 tirages, graine fixe) : de nouveaux jeux de données sont simulés à partir du modèle ajusté puis réajustés, ce qui calibre p-valeurs et intervalles lorsque les animaux sont peu nombreux. Sur des données simulées sans effet (3 animaux par groupe, 4 mesures par animal, 150 répétitions), le test de Wald asymptotique rejetait l’hypothèse nulle dans 12,7 % des cas au seuil de 5 %, contre 4,7 % pour le bootstrap. L’option Wald reste disponible ; ses résultats figurent aussi dans les colonnes `*_wald`. Les corrections Holm ou Benjamini–Hochberg sont appliquées à la famille des contrastes sélectionnés. Les intervalles affichés pour les contrastes sont ponctuels.

### Résultats et limites

Les graphiques peuvent être téléchargés en PDF, SVG ou PNG. Les pages de statistiques, courbes et lots proposent également des archives ZIP avec tableaux et paramètres d’analyse. Les images sont exportées à 300 dpi.

Les sweeps d’un enregistrement décrivent la variabilité de cet enregistrement ; ils ne remplacent pas les unités biologiques indépendantes. Les mesures automatisées restent inspectables dans les pages de tracés. Les détecteurs spontanés utilisent le premier canal. Le traitement par lots couvre potentiels d’action, AMPA, GABA et les paires de plasticité ; pour le fEPSP en lot, la référence CNQX est formée des N derniers sweeps de chaque fichier post.

L’état du projet, les contrôles réalisés et les limites connues sont décrits dans [POINT_PROJET.md](POINT_PROJET.md). L’application se lance avec `streamlit_app.py`.

### Citation

Le fichier `CITATION.cff` (bouton « Cite this repository » sur GitHub) donne la référence à jour ; auteur : Olivier J. Manzoni. Pour citer précisément la version 2.0.0, utilisez son DOI : [10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027). Pour citer le projet toutes versions confondues, utilisez le DOI concept : [10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815).

## English

### Modules

- **fEPSP plasticity (LTP/LTD)**: baseline and post-induction measurements with CNQX subtraction; charge (main measure), amplitude and 20–80% initial slope, optional fibre volley, selectable polarity, normalization, time bins, sweep-level raw measurements, and figures.
- **Whole-cell EPSC plasticity**: evoked EPSCs in voltage clamp, without CNQX subtraction; amplitude, charge, paired-pulse ratio, access resistance (Rs), membrane resistance and holding current from the test pulse, Rs quality control, and a per-cell summary ready for statistics.
- **Action potentials and intrinsic excitability**: intrinsic properties (including an exponential-fit membrane time constant), sweep-level measurements, and f-I / I-V curves; adjustable injection window checked against the file protocol.
- **Spontaneous AMPA and GABA events**: detection across every sweep, amplitude, kinetics, charge, retained-event tables, and per-cell summaries.
- **Batch analysis**: process multiple ABF recordings for action potentials, AMPA, or GABA, and baseline/post pairs for plasticity (fEPSP and whole cell), with a per-file log and bundled exports.
- **Population curves**: f-I / I-V curves and normalized plasticity time courses; average by cell and optionally by animal; show individual curves and SEM or 95% Student-t confidence intervals.
- **Statistics**: Welch, Mann–Whitney, paired t-test, Wilcoxon, and linear mixed models with parametric-bootstrap inference, effect sizes, intervals, multiple-comparison correction, and diagnostics.

### Install and run

From the repository root, using a dedicated Python environment (Python 3.10 or later):

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Run the automated checks with:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

The same tests run automatically on GitHub for every change (*Actions* tab).

### Data and identifiers

The analysis pages read Axon `.abf` files. Enter **Condition**, **Animal_ID**, and **Cell_ID** so biological identifiers remain in the exports and repeated measurements can be matched correctly.

Spontaneous-event analysis uses the first channel and expects current in pA. By default every sweep is analyzed: each is centred on its median and joined end to end; events within 20 ms of a junction are discarded, the inter-event interval spanning a junction is left empty, and the duration used for frequency excludes these margins. A single-sweep file gives exactly the same results as before; the “First only” option reproduces the former behaviour. For GABA, a robust z-score (median/MAD, as for AMPA) is available as an option; the default keeps the historical classic z-score. For AMPA, the second-pass amplitude factor (0.75 by default) is adjustable.

Intrinsic-excitability analysis expects voltage in mV and command current in pA or nA. The injection window defaults to 100–600 ms; it is adjustable, and the app warns when the protocol stored in the file does not match the chosen window. The depolarization-block threshold (−45 mV by default) is adjustable too. The membrane time constant is given by two methods: time to 63% (`Tau_ms`, historical) and a mono-exponential fit (`Tau_fit_ms`). Population curves accept `_Sweeps.csv` files exported by this analysis; current is converted to pA before grouping.

After subtraction of the mean CNQX trace, the fEPSP page measures the initial slope by regression on the rising phase between 20 and 80% of the peak, walking back from the peak: an artifact or a fibre volley that returns to baseline before the response does not enter the calculation. Values are positive whatever the polarity. The fibre volley, removed by the CNQX subtraction, is optionally measured on the raw trace. The charge (area) remains the main measure, shown first; amplitude and area are computed as before.

Whole-cell plasticity reads one baseline and one post-induction voltage-clamp file (pA or nA). The test pulse is detected from the command when the file contains it; otherwise its bounds and amplitude are entered manually. The `_Summary.csv` export holds one row per cell (late amplitude and charge as % of baseline, PPR, Rs, Rm, Ihold, Rs stability) and loads directly into the statistics page.

The statistics page accepts a long-format table or multiple group files. It distinguishes the independent experimental unit from repeated observations, matches paired observations by identifier, and reports missing rows. The mixed model is Gaussian, with a categorical condition and optional linear numeric factor, interaction, random slope, and nested level. By default its inference uses a parametric bootstrap (bootstrap-t, 999 draws, fixed seed): new data sets are simulated from the fitted model and refitted, which calibrates p-values and intervals when animals are few. On simulated null data (3 animals per group, 4 observations per animal, 150 replicates), the asymptotic Wald test rejected the null hypothesis in 12.7% of cases at the 5% level, versus 4.7% for the bootstrap. The Wald option remains available, and its results are also reported in the `*_wald` columns. Holm or Benjamini–Hochberg correction is applied across the selected contrast family. Contrast intervals are pointwise.

### Results and scope

Figures can be downloaded as PDF, SVG, or PNG. Statistics, population-curve, and batch pages also provide ZIP archives containing tables and analysis settings. Figures are exported at 300 dpi.

Sweeps from one recording describe within-recording variability; they do not replace independent biological units. Automated measurements remain inspectable in the trace views. Spontaneous-event detectors use the first channel. Batch processing covers action potentials, AMPA, GABA, and plasticity pairs; for fEPSP batches, the CNQX reference is the last N sweeps of each post file.

Project status, checks, and known limitations are described in [POINT_PROJET.md](POINT_PROJET.md) (in French). The app is launched with `streamlit_app.py`.

### Citation

The `CITATION.cff` file (“Cite this repository” button on GitHub) gives the current reference; author: Olivier J. Manzoni. For the specific version 2.0.0, cite its version DOI: [10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027). For the project across all versions, use the concept DOI: [10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815).
