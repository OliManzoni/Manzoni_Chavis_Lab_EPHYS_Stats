# Suite d’analyse électrophysiologique | Electrophysiology Analysis Suite

**Chavis-Manzoni Lab** — Application Streamlit pour l’analyse des enregistrements électrophysiologiques, l’enseignement et la préparation des résultats. L’interface est bilingue ; un guide débutant en français et en anglais est intégré au début de chaque outil.

This Streamlit application brings together electrophysiology analyses for laboratory use, teaching, and reproducible result export. The interface is bilingual, and every tool starts with a beginner guide in French and English.

**Archive Zenodo / Zenodo archive**: version 2.1.0 — [DOI de version / version DOI 10.5281/zenodo.24930271](https://doi.org/10.5281/zenodo.24930271) · version 2.0.0 — [10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027) · [DOI concept 10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815), qui renvoie vers la dernière version publiée / which resolves to the latest published version.

## Français

### Modules

- **Plasticité fEPSP (LTP/LTD)** : mesures baseline/post-induction avec soustraction CNQX ; charge (mesure principale), amplitude et pente initiale 20–80 %, volée de fibres en option, polarité au choix, normalisation, bins temporels, mesures brutes par sweep et figures.
- **Plasticité des EPSC en cellule entière** : EPSC évoqués en voltage-clamp, sans soustraction CNQX ; amplitude, charge, rapport de paires de pulses, suivi de la résistance d’accès (Rs), de la résistance membranaire et du courant de maintien à partir du test pulse, contrôle de qualité de Rs et résumé par cellule prêt pour les statistiques.
- **Pharmacologie (fEPSP et cellule entière)** : effet d’un agoniste ou d’un antagoniste sur la réponse évoquée, application unique (avec ou sans lavage) ou doses cumulées croissantes ; un ou plusieurs fichiers ABF mis bout à bout ; effet à l’état stable en % de la baseline, variation du courant de maintien, courbe dose-réponse de Hill (EC50/IC50, pente, effet maximal).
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

L’analyse spontanée traite le premier canal et attend un courant en pA. Par défaut, tous les sweeps sont analysés : chacun est centré sur sa médiane puis mis bout à bout ; les événements à moins de 20 ms d’une jonction sont écartés, l’intervalle inter-événements qui chevauche une jonction est laissé vide et la durée servant au calcul de la fréquence exclut ces marges. Un fichier à un seul sweep donne exactement les mêmes résultats qu’auparavant ; l’option « Premier seulement » reproduit l’ancien comportement. Pour le GABA, le z-score robuste (médiane/MAD, comme pour l’AMPA) est utilisé par défaut, avec un seuil de 3, une amplitude minimale de 10 pA (5 pA en sortant), un temps de montée maximal de 5 ms et une durée équivalente maximale de 50 ms : sur un enregistrement réel d’IPSC entrants, l’ancien réglage (z-score classique, filtres cinétiques de 1,5 et 4 ms) ne retenait qu’un seul événement. Avant la version 2.1.0, le détecteur GABA lisait de plus l’événement environ 13 ms après son pic, sur sa décroissance ; c’est corrigé (voir POINT_PROJET.md). Pour l’AMPA, le facteur d’amplitude de la seconde passe (0,75 par défaut) est réglable.

L’analyse d’excitabilité attend une tension en mV et un courant de commande en pA ou nA. La fenêtre d’injection est lue dans le protocole du fichier (100–600 ms si la commande n’est pas enregistrée) ; elle reste réglable. C’est important : pClamp place les épisodes après une période de maintien de 1/64 du sweep, si bien qu’un échelon nominal à 100 ms commence souvent plus tard (111,7 ms pour un sweep de 0,75 s). Avec une fenêtre à 100 ms, τm était surestimée d’environ 12 ms sur un enregistrement réel. Le seuil du bloc de dépolarisation (−45 mV par défaut) est également réglable. La constante de temps membranaire est fournie selon deux méthodes : temps pour atteindre 63 % (`Tau_ms`, historique) et ajustement mono-exponentiel (`Tau_fit_ms`). Les courbes de population acceptent les fichiers `_Sweeps.csv` issus de cette analyse ; l’unité du courant est convertie en pA avant regroupement.

La page fEPSP mesure, après soustraction de la trace CNQX moyenne, la pente initiale : la fenêtre 20–80 % est repérée une fois sur la réponse moyenne de baseline (en remontant depuis le pic), puis la pente de chaque sweep est ajustée dans cette fenêtre fixe, comme avec des curseurs fixes dans Clampfit. L’application affiche la variabilité de chaque mesure en baseline (CV) et signale une mesure trop variable (CV > 30 %) ; sur de petits fEPSP, la pente l’est souvent nettement plus que la charge. L’arrivée du CNQX est détectée automatiquement pour proposer la fin des sweeps post (avec une marge de 15 sweeps), et la durée d’induction est préremplie à partir des heures d’enregistrement des deux fichiers. Les valeurs sont positives quelle que soit la polarité. La volée de fibres, supprimée par la soustraction CNQX, est mesurée en option sur la trace brute. La charge (aire) reste la mesure principale, affichée en premier ; amplitude et aire sont calculées comme avant.

La plasticité en cellule entière lit un fichier baseline et un fichier post-induction en voltage-clamp (pA ou nA). Le test pulse est détecté dans la commande lorsque le fichier la contient ; sinon, ses bornes et son amplitude se saisissent à la main. Le canal du courant est proposé automatiquement (celui qui ne suit pas la commande de potentiel) : Clampex étiquette parfois mal les canaux (courant nommé « Vm_Scaled » en mV), auquel cas l’application le signale et le traite comme un courant en pA. L’artefact de stimulation est détecté sur la baseline (et confirmé sweep par sweep) pour placer les fenêtres zéro, pic et second pic ; les sweeps post sans stimulation (stimulateur arrêté) sont repérés et exclus de la sélection, avec un avertissement. La durée d’induction est préremplie d’après l’heure de début des fichiers. L’export `_Summary.csv` contient une ligne par cellule (amplitude et charge tardives en % de la baseline, PPR, Rs, Rm, Ihold, stabilité de Rs) et se charge directement dans la page statistique.

La page statistique accepte une table longue ou plusieurs fichiers de groupes. Elle distingue l’unité expérimentale indépendante des mesures répétées, aligne les paires sur leur identifiant et signale les lignes manquantes. Le modèle mixte est gaussien : condition catégorielle et, en option, facteur numérique linéaire, interaction, pente aléatoire et niveau imbriqué. Son inférence repose par défaut sur un bootstrap paramétrique (bootstrap-t, 999 tirages, graine fixe) : de nouveaux jeux de données sont simulés à partir du modèle ajusté puis réajustés, ce qui calibre p-valeurs et intervalles lorsque les animaux sont peu nombreux. Sur des données simulées sans effet (3 animaux par groupe, 4 mesures par animal, 150 répétitions), le test de Wald asymptotique rejetait l’hypothèse nulle dans 12,7 % des cas au seuil de 5 %, contre 4,7 % pour le bootstrap. L’option Wald reste disponible ; ses résultats figurent aussi dans les colonnes `*_wald`. Les corrections Holm ou Benjamini–Hochberg sont appliquées à la famille des contrastes sélectionnés. Les intervalles affichés pour les contrastes sont ponctuels.

Les pages de pharmacologie (fEPSP et cellule entière) lisent un ou plusieurs fichiers ABF, remis dans l’ordre de leur heure de début ; les sweeps sont numérotés à la suite et datés à partir de ces heures. On indique la molécule, l’unité, le sweep de début de chaque application et sa concentration (une seule application, ou des doses cumulées strictement croissantes), et le sweep de début du lavage s’il y en a un. Chaque phase est résumée sur ses dernières minutes (5 par défaut) : effet en % de la baseline, et variation absolue du courant de maintien en cellule entière. À partir de 3 concentrations, l’équation de Hill est ajustée (EC50/IC50, pente, effet maximal, R²). Les mesures sont celles des pages de plasticité ; en fEPSP, une référence CNQX de fin d’enregistrement peut être soustraite. Avec des doses cumulées, une dérive ou une désensibilisation se confond avec l’effet des fortes doses : une baseline stable et un contrôle de même durée sans molécule sont recommandés.

Les pages d’événements spontanés signalent un fichier qui ressemble à un enregistrement évoqué (artefact de stimulation au même moment dans chaque sweep) : sans cela, les artefacts étaient comptés comme des événements.

### Résultats et limites

Les graphiques peuvent être téléchargés en PDF, SVG ou PNG. Les pages de statistiques, courbes et lots proposent également des archives ZIP avec tableaux et paramètres d’analyse. Les images sont exportées à 300 dpi.

Les sweeps d’un enregistrement décrivent la variabilité de cet enregistrement ; ils ne remplacent pas les unités biologiques indépendantes. Les mesures automatisées restent inspectables dans les pages de tracés. Les détecteurs spontanés utilisent le premier canal. Le traitement par lots couvre potentiels d’action, AMPA, GABA et les paires de plasticité ; pour le fEPSP en lot, la référence CNQX est formée des N derniers sweeps de chaque fichier post.

L’état du projet, les contrôles réalisés et les limites connues sont décrits dans [POINT_PROJET.md](POINT_PROJET.md). L’application se lance avec `streamlit_app.py`.

### Citation

Le fichier `CITATION.cff` (bouton « Cite this repository » sur GitHub) donne la référence à jour ; auteur : Olivier J. Manzoni. Pour citer précisément la version 2.1.0, utilisez son DOI : [10.5281/zenodo.24930271](https://doi.org/10.5281/zenodo.24930271) (version 2.0.0 : [10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027)). Pour citer le projet toutes versions confondues, utilisez le DOI concept : [10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815).

## English

### Modules

- **fEPSP plasticity (LTP/LTD)**: baseline and post-induction measurements with CNQX subtraction; charge (main measure), amplitude and 20–80% initial slope, optional fibre volley, selectable polarity, normalization, time bins, sweep-level raw measurements, and figures.
- **Whole-cell EPSC plasticity**: evoked EPSCs in voltage clamp, without CNQX subtraction; amplitude, charge, paired-pulse ratio, access resistance (Rs), membrane resistance and holding current from the test pulse, Rs quality control, and a per-cell summary ready for statistics.
- **Pharmacology (fEPSP and whole cell)**: effect of an agonist or antagonist on the evoked response, single application (with or without washout) or cumulative increasing doses; one or several ABF files joined in order; steady-state effect as % of baseline, holding-current change, Hill dose-response fit (EC50/IC50, slope, maximal effect).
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

Spontaneous-event analysis uses the first channel and expects current in pA. By default every sweep is analyzed: each is centred on its median and joined end to end; events within 20 ms of a junction are discarded, the inter-event interval spanning a junction is left empty, and the duration used for frequency excludes these margins. A single-sweep file gives exactly the same results as before; the “First only” option reproduces the former behaviour. For GABA, the robust z-score (median/MAD, as for AMPA) is now the default, with threshold 3, minimum amplitude 10 pA (5 pA outward), maximum rise time 5 ms and maximum equivalent duration 50 ms: on a real recording of inward IPSCs, the former settings (classic z-score, 1.5 and 4 ms kinetic filters) kept a single event. Before version 2.1.0 the GABA detector also read each event about 13 ms after its peak, on its decay; this is fixed (see POINT_PROJET.md). For AMPA, the second-pass amplitude factor (0.75 by default) is adjustable.

Intrinsic-excitability analysis expects voltage in mV and command current in pA or nA. The injection window is read from the file protocol (100–600 ms when the command is not recorded) and remains adjustable. This matters: pClamp places epochs after a holding period of 1/64 of the sweep, so a nominal 100 ms step often starts later (111.7 ms for a 0.75 s sweep). With a window at 100 ms, τm was overestimated by about 12 ms on a real recording. The depolarization-block threshold (−45 mV by default) is adjustable too. The membrane time constant is given by two methods: time to 63% (`Tau_ms`, historical) and a mono-exponential fit (`Tau_fit_ms`). Population curves accept `_Sweeps.csv` files exported by this analysis; current is converted to pA before grouping.

After subtraction of the mean CNQX trace, the fEPSP page measures the initial slope: the 20–80% window is located once on the mean baseline response (walking back from the peak), then each sweep's slope is fitted in that fixed window, as with fixed cursors in Clampfit. The app reports each measure's baseline variability (CV) and flags an overly variable measure (CV > 30%); on small fEPSPs the slope is often much more variable than the charge. The CNQX wash-in is detected automatically to propose the end of the post sweeps (15-sweep margin), and the induction duration is prefilled from the recording times of both files. Values are positive whatever the polarity. The fibre volley, removed by the CNQX subtraction, is optionally measured on the raw trace. The charge (area) remains the main measure, shown first; amplitude and area are computed as before.

Whole-cell plasticity reads one baseline and one post-induction voltage-clamp file (pA or nA). The test pulse is detected from the command when the file contains it; otherwise its bounds and amplitude are entered manually. The current channel is suggested automatically (the one that does not follow the voltage command): Clampex sometimes mislabels channels (current named “Vm_Scaled” in mV), in which case the app says so and treats it as a current in pA. The stimulus artifact is detected on the baseline (and confirmed sweep by sweep) to place the zero, peak and second-peak windows; post sweeps without stimulation (stimulator stopped) are found and left out of the selection, with a warning. The induction duration is prefilled from the files’ start times. The `_Summary.csv` export holds one row per cell (late amplitude and charge as % of baseline, PPR, Rs, Rm, Ihold, Rs stability) and loads directly into the statistics page.

The statistics page accepts a long-format table or multiple group files. It distinguishes the independent experimental unit from repeated observations, matches paired observations by identifier, and reports missing rows. The mixed model is Gaussian, with a categorical condition and optional linear numeric factor, interaction, random slope, and nested level. By default its inference uses a parametric bootstrap (bootstrap-t, 999 draws, fixed seed): new data sets are simulated from the fitted model and refitted, which calibrates p-values and intervals when animals are few. On simulated null data (3 animals per group, 4 observations per animal, 150 replicates), the asymptotic Wald test rejected the null hypothesis in 12.7% of cases at the 5% level, versus 4.7% for the bootstrap. The Wald option remains available, and its results are also reported in the `*_wald` columns. Holm or Benjamini–Hochberg correction is applied across the selected contrast family. Contrast intervals are pointwise.

The pharmacology pages (fEPSP and whole cell) read one or several ABF files, ordered by their start times; sweeps are numbered consecutively and timed from those start times. Enter the drug, the unit, the start sweep and concentration of each application (a single application, or strictly increasing cumulative doses), and the washout start sweep if there is one. Each phase is summarized over its last minutes (5 by default): effect as % of baseline, and absolute holding-current change in whole cell. From 3 concentrations the Hill equation is fitted (EC50/IC50, slope, maximal effect, R²). Measurements are those of the plasticity pages; for fEPSPs, a CNQX reference at the end of the recording can be subtracted. With cumulative doses, drift or desensitization is confounded with the effect of high doses: a stable baseline and a time-matched control without drug are recommended.

The spontaneous-event pages flag a file that looks like an evoked recording (stimulus artifact at the same time in every sweep): otherwise the artifacts were counted as events.

### Results and scope

Figures can be downloaded as PDF, SVG, or PNG. Statistics, population-curve, and batch pages also provide ZIP archives containing tables and analysis settings. Figures are exported at 300 dpi.

Sweeps from one recording describe within-recording variability; they do not replace independent biological units. Automated measurements remain inspectable in the trace views. Spontaneous-event detectors use the first channel. Batch processing covers action potentials, AMPA, GABA, and plasticity pairs; for fEPSP batches, the CNQX reference is the last N sweeps of each post file.

Project status, checks, and known limitations are described in [POINT_PROJET.md](POINT_PROJET.md) (in French). The app is launched with `streamlit_app.py`.

### Citation

The `CITATION.cff` file (“Cite this repository” button on GitHub) gives the current reference; author: Olivier J. Manzoni. For the specific version 2.1.0, cite its version DOI: [10.5281/zenodo.24930271](https://doi.org/10.5281/zenodo.24930271) (version 2.0.0: [10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027)). For the project across all versions, use the concept DOI: [10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815).

## Licence / License

MIT — voir / see [LICENSE](LICENSE).
