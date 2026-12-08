# Suite d’analyse électrophysiologique | Electrophysiology Analysis Suite | Suite de análisis electrofisiológico | Suite di analisi elettrofisiologica

**Chavis-Manzoni Lab** — Application Streamlit pour l’analyse des enregistrements électrophysiologiques, l’enseignement et la préparation des résultats. L’interface est disponible en français, anglais, espagnol et italien ; un guide débutant est intégré au début de chaque outil.

This Streamlit application brings together electrophysiology analyses for laboratory use, teaching, and reproducible result export. The interface is available in French, English, Spanish and Italian, and every tool starts with a beginner guide.

Esta aplicación Streamlit reúne análisis electrofisiológicos para el laboratorio, la docencia y la exportación reproducible de resultados; la interfaz está disponible en francés, inglés, español e italiano.

Questa applicazione Streamlit riunisce analisi elettrofisiologiche per il laboratorio, la didattica e l'esportazione riproducibile dei risultati; l'interfaccia è disponibile in francese, inglese, spagnolo e italiano.

[Français](#français) · [English](#english) · [Español](#español) · [Italiano](#italiano)

**Archive Zenodo / Zenodo archive**: version 2.2.0 — [DOI de version / version DOI 10.5281/zenodo.24983272](https://doi.org/10.5281/zenodo.24983272) · version 2.1.0 — [10.5281/zenodo.24930271](https://doi.org/10.5281/zenodo.24930271) · version 2.0.0 — [10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027) · [DOI concept 10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815), qui renvoie vers la dernière version publiée / which resolves to the latest published version.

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

### Langues

L’interface est disponible en français, anglais, espagnol et italien (sélecteur en haut du menu latéral). Le français et l’anglais sont écrits dans le code ; l’espagnol et l’italien sont traduits à partir de l’anglais grâce aux catalogues `i18n/es.json` et `i18n/it.json` (`ephys_i18n.py`). Un texte absent d’un catalogue s’affiche en anglais. Les tableaux exportés gardent leurs noms de colonnes en anglais, pour que les pages restent compatibles entre elles. Pour corriger ou compléter une traduction, il suffit de modifier le catalogue.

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

Le fichier `CITATION.cff` (bouton « Cite this repository » sur GitHub) donne la référence à jour ; auteur : Olivier J. Manzoni. Pour citer précisément la version 2.2.0, utilisez son DOI : [10.5281/zenodo.24983272](https://doi.org/10.5281/zenodo.24983272) (version 2.1.0 : [10.5281/zenodo.24930271](https://doi.org/10.5281/zenodo.24930271) ; version 2.0.0 : [10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027)). Pour citer le projet toutes versions confondues, utilisez le DOI concept : [10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815).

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

### Languages

The interface is available in French, English, Spanish and Italian (selector at the top of the sidebar). French and English are written in the code; Spanish and Italian are translated from English through the catalogs `i18n/es.json` and `i18n/it.json` (`ephys_i18n.py`). Text missing from a catalog is shown in English. Exported tables keep English column names so that the pages stay compatible with one another. To correct or complete a translation, edit the catalog.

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

The `CITATION.cff` file (“Cite this repository” button on GitHub) gives the current reference; author: Olivier J. Manzoni. For the specific version 2.2.0, cite its version DOI: [10.5281/zenodo.24983272](https://doi.org/10.5281/zenodo.24983272) (version 2.1.0: [10.5281/zenodo.24930271](https://doi.org/10.5281/zenodo.24930271); version 2.0.0: [10.5281/zenodo.23559027](https://doi.org/10.5281/zenodo.23559027)). For the project across all versions, use the concept DOI: [10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815).

## Español

### Módulos

- **Plasticidad de fEPSP (LTP/LTD)**: medidas de línea de base y post-inducción con resta del CNQX; carga (medida principal), amplitud y pendiente inicial 20–80 %, volea de fibras opcional, polaridad seleccionable, normalización, intervalos temporales, medidas brutas por sweep y figuras.
- **Plasticidad de EPSC en célula entera**: EPSC evocados en fijación de voltaje, sin resta del CNQX; amplitud, carga, cociente de pulsos pareados, resistencia de acceso (Rs), resistencia de membrana y corriente de mantenimiento a partir del pulso de prueba, control de calidad de Rs y resumen por célula listo para la estadística.
- **Farmacología (fEPSP y célula entera)**: efecto de un agonista o antagonista sobre la respuesta evocada, aplicación única (con o sin lavado) o dosis acumuladas crecientes; uno o varios archivos ABF unidos en orden; efecto en estado estacionario en % de la línea de base, cambio de la corriente de mantenimiento, ajuste dosis-respuesta de Hill (EC50/IC50, pendiente, efecto máximo).
- **Potenciales de acción y excitabilidad intrínseca**: propiedades intrínsecas (incluida una constante de tiempo de membrana por ajuste exponencial), medidas por sweep y curvas f-I / I-V; ventana de inyección ajustable y contrastada con el protocolo del archivo.
- **Eventos espontáneos AMPA y GABA**: detección en todos los sweeps, amplitud, cinética, carga, tablas de eventos retenidos y resúmenes por célula.
- **Análisis por lotes**: procesa varios registros ABF de potenciales de acción, AMPA o GABA, y pares línea de base/post de plasticidad (fEPSP y célula entera), con un registro por archivo y exportaciones agrupadas.
- **Curvas de población**: curvas f-I / I-V y cinética de plasticidad normalizada; promedio por célula y, opcionalmente, por animal; curvas individuales y SEM o intervalos de confianza del 95 % (t de Student).
- **Estadística**: Welch, Mann–Whitney, prueba t emparejada, Wilcoxon y modelos lineales mixtos con inferencia por bootstrap paramétrico, tamaños del efecto, intervalos, corrección por comparaciones múltiples y diagnósticos.

### Idiomas

La interfaz está disponible en francés, inglés, español e italiano (selector en la parte superior del menú lateral). El francés y el inglés están escritos en el código; el español y el italiano se traducen a partir del inglés con los catálogos `i18n/es.json` e `i18n/it.json` (`ephys_i18n.py`). Un texto que falte en un catálogo se muestra en inglés. Las tablas exportadas conservan los nombres de columna en inglés para que las páginas sigan siendo compatibles entre sí. Para corregir o completar una traducción, basta con editar el catálogo correspondiente.

### Instalación y uso

Desde la raíz del repositorio, en un entorno de Python dedicado (Python 3.10 o posterior):

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

Las comprobaciones automáticas se ejecutan con:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

Las mismas pruebas se ejecutan automáticamente en GitHub con cada cambio (pestaña *Actions*).

### Datos e identificadores

Las páginas de análisis leen archivos Axon `.abf`. Indique **Condition**, **Animal_ID** y **Cell_ID** para que los identificadores biológicos se conserven en las exportaciones y las medidas repetidas puedan emparejarse correctamente.

El análisis de eventos espontáneos usa el primer canal y espera una corriente en pA. Por defecto se analizan todos los sweeps: cada uno se centra en su mediana y se unen uno tras otro; los eventos a menos de 20 ms de una unión se descartan, el intervalo entre eventos que cruza una unión se deja vacío y la duración usada para la frecuencia excluye esos márgenes. Un archivo de un solo sweep da exactamente los mismos resultados que antes; la opción «Solo el primero» reproduce el comportamiento anterior. Para GABA, el z-score robusto (mediana/MAD, como para AMPA) es ahora el valor por defecto, con umbral 3, amplitud mínima de 10 pA (5 pA en saliente), tiempo de subida máximo de 5 ms y duración equivalente máxima de 50 ms. Antes de la versión 2.1.0, el detector GABA leía además cada evento unos 13 ms después de su pico, en el decaimiento; está corregido (véase POINT_PROJET.md). Las páginas de eventos espontáneos señalan un archivo que parece un registro evocado (artefacto de estimulación en el mismo momento en cada sweep).

El análisis de excitabilidad intrínseca espera un voltaje en mV y una corriente de orden en pA o nA. La ventana de inyección se lee del protocolo del archivo (100–600 ms si la orden no está registrada) y sigue siendo ajustable: pClamp sitúa los epochs tras un periodo de mantenimiento de 1/64 del sweep, por lo que un escalón nominal a 100 ms empieza a menudo más tarde (111,7 ms para un sweep de 0,75 s). La constante de tiempo de membrana se da por dos métodos: tiempo hasta el 63 % (`Tau_ms`, histórico) y ajuste monoexponencial (`Tau_fit_ms`).

Tras restar la traza media de CNQX, la página de fEPSP mide la pendiente inicial en una ventana 20–80 % fija, localizada una vez en la respuesta media de la línea de base, como con cursores fijos en Clampfit. La aplicación muestra la variabilidad de cada medida en la línea de base (CV) y señala una medida demasiado variable (CV > 30 %). La llegada del CNQX se detecta automáticamente para proponer el final de los sweeps post (margen de 15 sweeps), y la duración de la inducción se rellena a partir de las horas de registro. La carga (área) sigue siendo la medida principal.

La plasticidad en célula entera lee un archivo de línea de base y otro post-inducción en fijación de voltaje. El pulso de prueba se detecta en la orden cuando el archivo la contiene. El canal de la corriente se propone automáticamente (el que no sigue la orden de potencial): Clampex etiqueta a veces mal los canales (corriente llamada «Vm_Scaled» en mV), en cuyo caso la aplicación lo indica y lo trata como una corriente en pA. El artefacto de estimulación se detecta en la línea de base para colocar las ventanas cero, pico y segundo pico; los sweeps post sin estimulación se detectan y se dejan fuera de la selección, con un aviso. La exportación `_Summary.csv` contiene una fila por célula y se carga directamente en la página de estadística.

Las páginas de farmacología leen uno o varios archivos ABF, ordenados por su hora de inicio. Se indica el fármaco, la unidad, el sweep de inicio y la concentración de cada aplicación (aplicación única o dosis acumuladas estrictamente crecientes) y, si lo hay, el sweep de inicio del lavado. Cada fase se resume en sus últimos minutos (5 por defecto). A partir de 3 concentraciones se ajusta la ecuación de Hill. Con dosis acumuladas, una deriva o una desensibilización se confunde con el efecto de las dosis altas: se recomiendan una línea de base estable y un control de igual duración sin fármaco.

La página de estadística acepta una tabla en formato largo o varios archivos por grupo. Distingue la unidad experimental independiente de las observaciones repetidas y empareja las observaciones por identificador. El modelo mixto es gaussiano; por defecto su inferencia usa un bootstrap paramétrico (bootstrap-t, 999 extracciones, semilla fija), que calibra valores p e intervalos cuando hay pocos animales: con datos simulados sin efecto, el test de Wald asintótico rechazaba la hipótesis nula en el 12,7 % de los casos al 5 %, frente al 4,7 % del bootstrap. Se aplican correcciones de Holm o Benjamini–Hochberg a la familia de contrastes seleccionada.

### Resultados y alcance

Las figuras pueden descargarse en PDF, SVG o PNG (300 dpi). Las páginas de estadística, curvas y lotes ofrecen además archivos ZIP con las tablas y los ajustes del análisis. Los sweeps de un registro describen la variabilidad de ese registro; no sustituyen a las unidades biológicas independientes. El estado del proyecto, las comprobaciones y los límites conocidos se describen en [POINT_PROJET.md](POINT_PROJET.md) (en francés).

### Cita

El archivo `CITATION.cff` (botón «Cite this repository» en GitHub) da la referencia actual; autor: Olivier J. Manzoni. Para la versión 2.2.0, cite su DOI de versión: [10.5281/zenodo.24983272](https://doi.org/10.5281/zenodo.24983272) (versión 2.1.0: [10.5281/zenodo.24930271](https://doi.org/10.5281/zenodo.24930271)). Para el proyecto en todas sus versiones, use el DOI concepto: [10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815).

## Italiano

### Moduli

- **Plasticità dei fEPSP (LTP/LTD)**: misure di linea di base e post-induzione con sottrazione del CNQX; carica (misura principale), ampiezza e pendenza iniziale 20–80%, volée di fibre opzionale, polarità selezionabile, normalizzazione, intervalli temporali, misure grezze per sweep e figure.
- **Plasticità degli EPSC in cellula intera**: EPSC evocati in voltage clamp, senza sottrazione del CNQX; ampiezza, carica, rapporto di impulsi appaiati, resistenza di accesso (Rs), resistenza di membrana e corrente di mantenimento dall'impulso di test, controllo di qualità di Rs e riepilogo per cellula pronto per la statistica.
- **Farmacologia (fEPSP e cellula intera)**: effetto di un agonista o antagonista sulla risposta evocata, applicazione singola (con o senza lavaggio) o dosi cumulative crescenti; uno o più file ABF uniti in ordine; effetto allo stato stazionario in % della linea di base, variazione della corrente di mantenimento, fit dose-risposta di Hill (EC50/IC50, pendenza, effetto massimo).
- **Potenziali d'azione ed eccitabilità intrinseca**: proprietà intrinseche (compresa una costante di tempo di membrana da fit esponenziale), misure per sweep e curve f-I / I-V; finestra di iniezione regolabile e confrontata con il protocollo del file.
- **Eventi spontanei AMPA e GABA**: rilevamento su tutti gli sweep, ampiezza, cinetica, carica, tabelle degli eventi conservati e riepiloghi per cellula.
- **Analisi in lotto**: elabora più registrazioni ABF di potenziali d'azione, AMPA o GABA, e coppie linea di base/post di plasticità (fEPSP e cellula intera), con un registro per file ed esportazioni raggruppate.
- **Curve di popolazione**: curve f-I / I-V e cinetiche di plasticità normalizzate; media per cellula e, facoltativamente, per animale; curve individuali e SEM o intervalli di confidenza al 95% (t di Student).
- **Statistica**: Welch, Mann–Whitney, test t appaiato, Wilcoxon e modelli lineari misti con inferenza per bootstrap parametrico, dimensioni dell'effetto, intervalli, correzione per confronti multipli e diagnostica.

### Lingue

L'interfaccia è disponibile in francese, inglese, spagnolo e italiano (selettore in alto nel menu laterale). Francese e inglese sono scritti nel codice; spagnolo e italiano sono tradotti dall'inglese tramite i cataloghi `i18n/es.json` e `i18n/it.json` (`ephys_i18n.py`). Un testo assente da un catalogo è mostrato in inglese. Le tabelle esportate mantengono i nomi delle colonne in inglese, perché le pagine restino compatibili tra loro. Per correggere o completare una traduzione basta modificare il catalogo corrispondente.

### Installazione e avvio

Dalla radice del repository, in un ambiente Python dedicato (Python 3.10 o successivo):

```bash
python -m pip install -r requirements.txt
streamlit run streamlit_app.py
```

I controlli automatici si eseguono con:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

Gli stessi test vengono eseguiti automaticamente su GitHub a ogni modifica (scheda *Actions*).

### Dati e identificativi

Le pagine di analisi leggono file Axon `.abf`. Inserite **Condition**, **Animal_ID** e **Cell_ID** perché gli identificativi biologici restino nelle esportazioni e le misure ripetute possano essere appaiate correttamente.

L'analisi degli eventi spontanei usa il primo canale e richiede una corrente in pA. Per impostazione predefinita sono analizzati tutti gli sweep: ciascuno è centrato sulla sua mediana e sono uniti uno dopo l'altro; gli eventi a meno di 20 ms da una giunzione sono scartati, l'intervallo tra eventi che attraversa una giunzione è lasciato vuoto e la durata usata per la frequenza esclude questi margini. Un file a sweep singolo dà esattamente gli stessi risultati di prima; l'opzione «Solo il primo» riproduce il comportamento precedente. Per GABA, lo z-score robusto (mediana/MAD, come per AMPA) è ora predefinito, con soglia 3, ampiezza minima 10 pA (5 pA in uscita), tempo di salita massimo 5 ms e durata equivalente massima 50 ms. Prima della versione 2.1.0 il rilevatore GABA leggeva inoltre ogni evento circa 13 ms dopo il suo picco, sul decadimento; è corretto (vedi POINT_PROJET.md). Le pagine degli eventi spontanei segnalano un file che sembra una registrazione evocata (artefatto di stimolazione nello stesso momento in ogni sweep).

L'analisi dell'eccitabilità intrinseca richiede un voltaggio in mV e una corrente di comando in pA o nA. La finestra di iniezione è letta dal protocollo del file (100–600 ms se il comando non è registrato) e resta regolabile: pClamp colloca le epoche dopo un periodo di mantenimento di 1/64 dello sweep, quindi un gradino nominale a 100 ms inizia spesso più tardi (111,7 ms per uno sweep di 0,75 s). La costante di tempo di membrana è fornita con due metodi: tempo per raggiungere il 63% (`Tau_ms`, storico) e fit monoesponenziale (`Tau_fit_ms`).

Dopo la sottrazione della traccia media in CNQX, la pagina dei fEPSP misura la pendenza iniziale in una finestra 20–80% fissa, individuata una volta sulla risposta media della linea di base, come con cursori fissi in Clampfit. L'applicazione mostra la variabilità di ogni misura nella linea di base (CV) e segnala una misura troppo variabile (CV > 30%). L'arrivo del CNQX è rilevato automaticamente per proporre la fine degli sweep post (margine di 15 sweep), e la durata dell'induzione è precompilata dagli orari di registrazione. La carica (area) resta la misura principale.

La plasticità in cellula intera legge un file di linea di base e uno post-induzione in voltage clamp. L'impulso di test è rilevato nel comando quando il file lo contiene. Il canale della corrente è proposto automaticamente (quello che non segue il comando di potenziale): Clampex a volte etichetta male i canali (corrente chiamata «Vm_Scaled» in mV); in tal caso l'applicazione lo segnala e lo tratta come una corrente in pA. L'artefatto di stimolazione è rilevato sulla linea di base per posizionare le finestre zero, picco e secondo picco; gli sweep post senza stimolazione sono rilevati ed esclusi dalla selezione, con un avviso. L'esportazione `_Summary.csv` contiene una riga per cellula e si carica direttamente nella pagina di statistica.

Le pagine di farmacologia leggono uno o più file ABF, ordinati per orario di inizio. Si indicano il farmaco, l'unità, lo sweep di inizio e la concentrazione di ogni applicazione (applicazione singola o dosi cumulative strettamente crescenti) e, se c'è, lo sweep di inizio del lavaggio. Ogni fase è riassunta sui suoi ultimi minuti (5 per impostazione predefinita). Da 3 concentrazioni si stima l'equazione di Hill. Con dosi cumulative, una deriva o una desensibilizzazione si confonde con l'effetto delle dosi alte: si raccomandano una linea di base stabile e un controllo di pari durata senza farmaco.

La pagina di statistica accetta una tabella in formato lungo o più file per gruppo. Distingue l'unità sperimentale indipendente dalle osservazioni ripetute e appaia le osservazioni per identificativo. Il modello misto è gaussiano; per impostazione predefinita la sua inferenza usa un bootstrap parametrico (bootstrap-t, 999 estrazioni, seme fisso), che calibra valori p e intervalli quando gli animali sono pochi: su dati simulati senza effetto, il test di Wald asintotico rifiutava l'ipotesi nulla nel 12,7% dei casi al 5%, contro il 4,7% del bootstrap. Le correzioni di Holm o Benjamini–Hochberg si applicano alla famiglia di contrasti selezionata.

### Risultati e ambito

Le figure possono essere scaricate in PDF, SVG o PNG (300 dpi). Le pagine di statistica, curve e lotti offrono anche archivi ZIP con le tabelle e le impostazioni dell'analisi. Gli sweep di una registrazione descrivono la variabilità di quella registrazione; non sostituiscono le unità biologiche indipendenti. Lo stato del progetto, i controlli e i limiti noti sono descritti in [POINT_PROJET.md](POINT_PROJET.md) (in francese).

### Citazione

Il file `CITATION.cff` (pulsante «Cite this repository» su GitHub) fornisce il riferimento attuale; autore: Olivier J. Manzoni. Per la versione 2.2.0, citate il suo DOI di versione: [10.5281/zenodo.24983272](https://doi.org/10.5281/zenodo.24983272) (versione 2.1.0: [10.5281/zenodo.24930271](https://doi.org/10.5281/zenodo.24930271)). Per il progetto in tutte le sue versioni, usate il DOI concept: [10.5281/zenodo.19910815](https://doi.org/10.5281/zenodo.19910815).

## Licence / License / Licencia / Licenza

MIT — voir / see / véase / vedi [LICENSE](LICENSE).
