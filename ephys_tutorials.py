"""Beginner guides shown at the top of each suite page (French and English; Spanish and Italian via ephys_i18n)."""

import streamlit as st

from ephys_i18n import install as _install_i18n

_install_i18n()

GUIDES = {
    "overview": {
        "Français": (
            "Bien démarrer",
            "Cette suite regroupe plusieurs outils indépendants. Choisissez une page dans le menu de gauche, puis lisez son guide avant de charger les données.",
            [
                "Choisissez la langue (**Français**, **English**, **Español** ou **Italiano**) dans le sélecteur en haut du menu latéral.",
                "Ouvrez l’analyse correspondant à votre protocole : plasticité (fEPSP ou EPSC en cellule entière), pharmacologie (agoniste ou antagoniste, doses cumulées), excitabilité, événements spontanés, lots, courbes ou statistiques.",
                "Respectez les formats d’entrée indiqués par chaque outil. Les fichiers ABF sont utilisés pour les analyses de traces ; les outils de population et de statistiques lisent les tableaux CSV exportés.",
                "Renseignez les identifiants biologiques (**Condition**, **Animal_ID**, **Cell_ID**) lorsque l’outil le demande, puis vérifiez les tracés et les tableaux avant d’interpréter les résultats.",
                "Téléchargez les tableaux et figures depuis le bouton d’export de la page. Le README (français, anglais, espagnol, italien) décrit les entrées, les sorties et les limites de la suite.",
            ],
        ),
        "English": (
            "Getting started",
            "The suite contains several independent tools. Choose a page from the left menu and read its guide before uploading data.",
            [
                "Choose the language (**Français**, **English**, **Español** or **Italiano**) from the selector at the top of the sidebar.",
                "Open the analysis that matches your protocol: plasticity (fEPSP or whole-cell EPSC), pharmacology (agonist or antagonist, cumulative doses), excitability, spontaneous events, batch processing, curves, or statistics.",
                "Use the input format requested by each tool. ABF files are used for trace analyses; population and statistics tools read exported CSV tables.",
                "Enter biological identifiers (**Condition**, **Animal_ID**, **Cell_ID**) when requested, and inspect traces and tables before interpreting results.",
                "Download tables and figures from the page export button. The README (French, English, Spanish, Italian) describes inputs, outputs, and suite limitations.",
            ],
        ),
    },
    "ltp": {
        "Français": (
            "Guide débutant — Plasticité LTP/LTD",
            "Comparez un enregistrement de référence (baseline) à un enregistrement après induction.",
            [
                "Chargez les deux fichiers ABF correspondants. Les acquisitions doivent avoir la même fréquence d’échantillonnage et la même longueur de sweep pour la soustraction CNQX.",
                "Vérifiez l’identifiant de l’animal, l’intervalle des sweeps et la durée d’induction (préremplis à partir des fichiers) ainsi que la fenêtre de référence utilisée pour définir 100 %.",
                "Sélectionnez les sweeps baseline, post-induction et CNQX ; la fin des sweeps post est proposée automatiquement avant l’arrivée du CNQX, à vérifier sur la dynamique brute. Réglez ensuite le zoom, la polarité et les fenêtres de mesure du niveau de base et du pic fEPSP ; la fenêtre du pic doit commencer après la volée de fibres. Cochez la volée de fibres pour suivre la stabilité de la stimulation.",
                "Dans l’onglet d’inspection, vérifiez visuellement les traces et les fenêtres. Revenez aux réglages si le pic ou la ligne de base sont mal définis.",
                "Lancez l’extraction, examinez les mesures brutes et normalisées (la charge est la mesure principale ; l’amplitude et la pente 20–80 % sont fournies à côté), puis exportez le tableau CSV et les figures.",
            ],
        ),
        "English": (
            "Beginner guide — LTP/LTD plasticity",
            "Compare a baseline recording with a recording acquired after induction.",
            [
                "Upload the matching ABF files. Sampling rate and sweep length must match for CNQX subtraction.",
                "Check the animal identifier, the sweep interval and induction duration (prefilled from the files), and the reference window used to define 100%.",
                "Select baseline, post-induction, and CNQX sweeps; the end of the post sweeps is proposed automatically before the CNQX wash-in, to be checked on the raw dynamics. Then set the zoom, the polarity, and the measurement windows for baseline and the fEPSP peak; the peak window must start after the fibre volley. Tick the fibre volley to monitor stimulus stability.",
                "Inspect the traces and windows in the inspection tab. Adjust the settings if the peak or baseline is misplaced.",
                "Run extraction, review raw and normalized measurements (charge is the main measure; amplitude and the 20–80% slope are given alongside), then export the CSV table and figures.",
            ],
        ),
    },
    "wc_ltp": {
        "Français": (
            "Guide débutant — Plasticité des EPSC en cellule entière",
            "Suivez l’EPSC évoqué d’une cellule en voltage-clamp avant et après un protocole d’induction (LTP/LTD), sans soustraction CNQX.",
            [
                "Chargez le fichier baseline et le fichier post-induction. Ils peuvent avoir des longueurs différentes ; le protocole de pairing ou de tétanos n’est pas chargé. Le canal du courant est proposé automatiquement (celui qui ne suit pas la commande) ; si Clampex l’a mal étiqueté (par exemple « Vm_Scaled » en mV), l’application le signale et le traite comme un courant en pA.",
                "Vérifiez l’intervalle entre sweeps, la durée de l’induction (préremplie d’après l’heure de début des deux fichiers), la référence 100 % (fin de la baseline) et la fenêtre tardive à résumer (par exemple les 10 dernières minutes).",
                "Les fenêtres zéro, pic et second pic (paires de pulses) sont placées automatiquement autour de l’artefact de stimulation détecté ; vérifiez-les et ajustez-les si besoin. Si la stimulation s’arrête pendant le post, un avertissement l’indique et la sélection est coupée avant.",
                "Vérifiez le test pulse : l’application le détecte dans la commande quand c’est possible. Rs, Rm et Ihold sont suivis à chaque sweep ; les sweeps dont Rs varie de plus de 20 % sont signalés et peuvent être exclus.",
                "Contrôlez les traces moyennes et la vue sweep par sweep dans l’onglet Inspection, puis la dynamique brute (amplitude, Rs, Ihold) avant d’interpréter la courbe normalisée.",
                "Exportez le résumé de la cellule : il se charge tel quel dans la page Statistiques (une ligne par cellule, Animal_ID comme unité indépendante).",
            ],
        ),
        "English": (
            "Beginner guide — Whole-cell EPSC plasticity",
            "Follow one cell’s evoked EPSC in voltage clamp before and after an induction protocol (LTP/LTD), without CNQX subtraction.",
            [
                "Upload the baseline and post-induction files. Their lengths may differ; the pairing or tetanus file is not loaded. The current channel is suggested automatically (the one that does not follow the command); if Clampex mislabeled it (e.g. “Vm_Scaled” in mV), the app says so and treats it as a current in pA.",
                "Check the sweep interval, the induction duration (prefilled from the start times of the two files), the 100% reference (end of baseline), and the late window to summarize (e.g. the last 10 minutes).",
                "Zero, peak and second-peak (paired pulses) windows are placed automatically around the detected stimulus artifact; check and adjust them if needed. If stimulation stops during the post file, a warning says so and the selection ends before it.",
                "Check the test pulse: the app detects it from the command when possible. Rs, Rm and Ihold are tracked every sweep; sweeps whose Rs changes by more than 20% are flagged and can be excluded.",
                "Inspect the mean traces and the sweep-by-sweep viewer in the Inspection tab, then the raw dynamics (amplitude, Rs, Ihold), before interpreting the normalized curve.",
                "Export the cell summary: it loads directly into the Statistics page (one row per cell, Animal_ID as the independent unit).",
            ],
        ),
    },
    "pharma": {
        "Français": (
            "Guide débutant — Pharmacologie",
            "Mesurez l’effet d’un agoniste ou d’un antagoniste sur la réponse évoquée, en application unique ou en doses cumulées croissantes.",
            [
                "Chargez l’enregistrement : un seul fichier continu, ou plusieurs fichiers successifs (baseline, application, lavage). Ils sont remis dans l’ordre de leur heure de début et les sweeps sont numérotés à la suite (0 à N−1) ; les pauses entre fichiers sont du temps réel.",
                "Indiquez la molécule, l’unité de concentration et le protocole. Application unique : sweep de début et concentration. Doses cumulées : une ligne par dose (sweep de début, concentration), concentrations croissantes. Cochez le lavage si l’application se termine et indiquez son sweep de début.",
                "Réglez la fenêtre d’état stable (5 dernières minutes de chaque phase par défaut). Les fenêtres de mesure sont placées autour de l’artefact de stimulation détecté ; vérifiez-les. En fEPSP, une référence CNQX de fin d’enregistrement peut être soustraite (arrivée du CNQX proposée automatiquement).",
                "Contrôlez les traces moyennes de chaque phase, la vue sweep par sweep et le décours temporel : la baseline doit être stable avant la première application. Les sweeps sans stimulation sont exclus et signalés.",
                "Lisez l’effet en % de la baseline pour chaque concentration et le lavage ; en cellule entière, la variation du courant de maintien (pA). À partir de 3 concentrations, la courbe dose-réponse donne EC50/IC50, pente de Hill et effet maximal.",
                "Exportez le résumé de la cellule (page Statistiques) et le tableau par concentration (courbes de population).",
            ],
        ),
        "English": (
            "Beginner guide — Pharmacology",
            "Measure the effect of an agonist or antagonist on the evoked response, as a single application or cumulative increasing doses.",
            [
                "Upload the recording: one continuous file, or several successive files (baseline, application, washout). They are ordered by start time and sweeps are numbered consecutively (0 to N−1); gaps between files are real time.",
                "Enter the drug, the concentration unit and the protocol. Single application: start sweep and concentration. Cumulative doses: one row per dose (start sweep, concentration), increasing concentrations. Tick washout if the application ends and give its start sweep.",
                "Set the steady-state window (last 5 minutes of each phase by default). Measurement windows are placed around the detected stimulus artifact; check them. For fEPSPs, a CNQX reference at the end of the recording can be subtracted (wash-in proposed automatically).",
                "Check the mean traces of each phase, the sweep-by-sweep viewer and the time course: the baseline should be stable before the first application. Unstimulated sweeps are excluded and reported.",
                "Read the effect as % of baseline for each concentration and the washout; in whole cell, the holding-current change (pA). From 3 concentrations, the dose-response curve gives the EC50/IC50, Hill slope and maximal effect.",
                "Export the cell summary (Statistics page) and the per-concentration table (population curves).",
            ],
        ),
    },
    "spikes": {
        "Français": (
            "Guide débutant — Potentiels d’action et excitabilité",
            "Analysez un enregistrement en current-clamp pour décrire l’excitabilité intrinsèque et la forme des potentiels d’action.",
            [
                "Chargez un fichier ABF en tension (mV) avec des sweeps de courant injecté. La fenêtre d’injection est lue dans le protocole du fichier (pClamp décale souvent l’échelon après 100 ms) ; vérifiez-la dans le menu latéral.",
                "Réglez le seuil de potentiel d’action et le seuil dV/dt. Ces réglages influencent la détection : inspectez toujours les sweeps.",
                "Examinez les mesures de repos, résistance d’entrée, constante de temps, rhéobase et morphologie des potentiels d’action.",
                "Vérifiez les sweeps exclus pour bloc de dépolarisation et les courbes f-I / I-V avant de retenir les résultats.",
                "Exportez le profil global et les résultats par sweep. Les fichiers par sweep peuvent ensuite alimenter l’outil de courbes de population.",
            ],
        ),
        "English": (
            "Beginner guide — Action potentials and excitability",
            "Analyze a current-clamp recording to describe intrinsic excitability and action-potential shape.",
            [
                "Upload an ABF file containing voltage (mV) and injected-current sweeps. The injection window is read from the file protocol (pClamp often shifts the step after 100 ms); check it in the sidebar.",
                "Set the action-potential voltage threshold and dV/dt threshold. These settings affect detection, so inspect the sweeps.",
                "Review resting properties, input resistance, time constant, rheobase, and action-potential morphology.",
                "Check sweeps excluded for depolarization block and inspect the f-I / I-V curves before using the results.",
                "Export the global profile and sweep-level results. Sweep exports can be used in the population-curves tool.",
            ],
        ),
    },
    "ampa": {
        "Français": (
            "Guide débutant — Événements spontanés AMPA",
            "Détectez et caractérisez les événements spontanés dans un enregistrement de courant.",
            [
                "Chargez un enregistrement spontané continu en courant (pA). L’outil analyse le premier canal et, par défaut, tous les sweeps mis bout à bout. Si le fichier ressemble à un enregistrement évoqué (artefact de stimulation au même moment dans chaque sweep), un avertissement renvoie vers la bonne page.",
                "Commencez par les réglages de ligne de base et de filtre, puis ajustez le seuil de détection et les filtres d’amplitude et de temps de montée.",
                "Inspectez les événements détectés et leurs formes d’onde. Un seuil trop bas peut retenir du bruit ; un seuil trop élevé peut manquer des événements.",
                "Vérifiez le nombre et la fréquence des événements ainsi que les mesures d’amplitude, de charge et de cinétique.",
                "Exportez les événements retenus, le résumé par cellule, les paramètres et les figures.",
            ],
        ),
        "English": (
            "Beginner guide — Spontaneous AMPA events",
            "Detect and characterize spontaneous events in a current recording.",
            [
                "Upload a continuous spontaneous recording in current (pA). The tool analyzes the first channel and, by default, every sweep joined end to end. If the file looks like an evoked recording (stimulus artifact at the same time in every sweep), a warning points to the right page.",
                "Start with baseline and filter settings, then adjust the detection threshold and amplitude and rise-time filters.",
                "Inspect detected events and their waveforms. A threshold that is too low may retain noise; one that is too high may miss events.",
                "Review event count and frequency, as well as amplitude, charge, and kinetic measurements.",
                "Export retained events, the per-cell summary, analysis settings, and figures.",
            ],
        ),
    },
    "gaba": {
        "Français": (
            "Guide débutant — Événements spontanés GABA",
            "Détectez et caractérisez les événements spontanés GABA en tenant compte de leur polarité.",
            [
                "Chargez un enregistrement spontané continu en courant (pA). L’outil analyse le premier canal et, par défaut, tous les sweeps mis bout à bout. Si le fichier ressemble à un enregistrement évoqué (artefact de stimulation au même moment dans chaque sweep), un avertissement renvoie vers la bonne page.",
                "Choisissez la polarité observée dans vos conditions d’enregistrement (courants entrants ou sortants).",
                "Réglez la ligne de base, le filtre et le seuil, puis ajustez les filtres d’amplitude, de montée et de décroissance. Par défaut : z-score robuste, seuil 3, amplitude ≥ 10 pA (5 pA en sortant), montée ≤ 5 ms, durée équivalente ≤ 50 ms.",
                "Inspectez les événements retenus et les formes d’onde moyennes. Confirmez que la polarité et les filtres correspondent au signal attendu.",
                "Vérifiez les mesures par événement et le résumé, puis exportez les tableaux, paramètres et figures.",
            ],
        ),
        "English": (
            "Beginner guide — Spontaneous GABA events",
            "Detect and characterize spontaneous GABA events while accounting for signal polarity.",
            [
                "Upload a continuous spontaneous recording in current (pA). The tool analyzes the first channel and, by default, every sweep joined end to end. If the file looks like an evoked recording (stimulus artifact at the same time in every sweep), a warning points to the right page.",
                "Choose the polarity observed under your recording conditions (inward or outward currents).",
                "Set baseline, filter, and threshold, then adjust amplitude, rise-time, and decay filters. Defaults: robust z-score, threshold 3, amplitude ≥ 10 pA (5 pA outward), rise ≤ 5 ms, equivalent duration ≤ 50 ms.",
                "Inspect retained events and average waveforms. Confirm that polarity and filters match the expected signal.",
                "Review event-level measurements and the summary, then export tables, settings, and figures.",
            ],
        ),
    },
    "batch": {
        "Français": (
            "Guide débutant — Traitement par lots",
            "Appliquez le même type d’analyse à plusieurs fichiers ABF et obtenez un résumé regroupé.",
            [
                "Choisissez potentiels d’action, événements AMPA, événements GABA, ou plasticité (fEPSP ou cellule entière). Un lot ne peut contenir qu’un seul type d’analyse.",
                "Chargez les fichiers ABF et renseignez Condition, Animal_ID et Cell_ID dans le tableau de métadonnées. Pour la plasticité, chargez séparément baselines et fichiers post, puis vérifiez les associations proposées.",
                "Réglez les paramètres communs. Pour GABA, vérifiez aussi la polarité ; pour l’excitabilité, la fenêtre d’injection est lue dans chaque fichier ; pour le fEPSP, l’arrivée du CNQX et la durée d’induction sont déterminées par fichier. Les paramètres sont appliqués à tous les fichiers du lot.",
                "Lancez l’analyse et consultez le journal fichier par fichier. Corrigez ou retirez les fichiers signalés en échec.",
                "Vérifiez le résumé et la figure, puis téléchargez l’archive contenant résultats, paramètres et journal de traitement.",
            ],
        ),
        "English": (
            "Beginner guide — Batch analysis",
            "Apply the same analysis to several ABF files and create a combined summary.",
            [
                "Choose action potentials, AMPA events, GABA events, or plasticity (fEPSP or whole cell). A batch can contain only one analysis type.",
                "Upload ABF files and enter Condition, Animal_ID, and Cell_ID in the metadata table. For plasticity, upload baselines and post files separately, then check the proposed pairs.",
                "Set shared parameters. For GABA, also check polarity; for excitability, the injection window is read from each file; for fEPSP, the CNQX wash-in and induction duration are determined per file. The same settings are applied to every file in the batch.",
                "Run the analysis and review the per-file log. Fix or remove files marked as failed.",
                "Review the summary and figure, then download the archive containing results, settings, and processing log.",
            ],
        ),
    },
    "curves": {
        "Français": (
            "Guide débutant — Courbes de population",
            "Regroupez les résultats par sweep pour visualiser les courbes f-I et I-V de plusieurs cellules ou animaux.",
            [
                "Choisissez le type de courbes. Pour l’excitabilité, importez les fichiers CSV par sweep de l’analyse des potentiels d’action ; pour les cinétiques de plasticité, les fichiers `_Sweeps.csv` des pages de plasticité ou du traitement par lots.",
                "Complétez Condition, Animal_ID, Cell_ID et l’unité du courant dans le tableau. Les unités nA sont converties en pA.",
                "Choisissez l’unité de résumé : cellule ou animal. Le choix doit suivre le plan expérimental ; les cellules d’un même animal ne sont pas des animaux indépendants.",
                "Choisissez SEM ou IC à 95 % et décidez si les courbes individuelles doivent être affichées.",
                "Interprétez les bandes comme l’incertitude descriptive à chaque courant : elles ne constituent pas un test de différence entre conditions. Téléchargez l’archive pour conserver figures, tableaux et paramètres.",
            ],
        ),
        "English": (
            "Beginner guide — Population curves",
            "Group sweep-level results to visualize f-I and I-V curves across cells or animals.",
            [
                "Choose the curve type. For excitability, upload sweep-level CSV files from the action-potential analysis; for plasticity time courses, the `_Sweeps.csv` files from the plasticity pages or the batch analysis.",
                "Complete Condition, Animal_ID, Cell_ID, and current unit in the table. nA values are converted to pA.",
                "Choose the summary unit: cell or animal. Match this to the experimental design; cells from one animal are not independent animals.",
                "Choose SEM or 95% confidence intervals and decide whether to show individual curves.",
                "Interpret bands as descriptive uncertainty at each current; they are not a test of differences between conditions. Download the archive to retain figures, tables, and settings.",
            ],
        ),
    },
    "stats": {
        "Français": (
            "Guide débutant — Comparaisons statistiques",
            "Comparez des mesures en déclarant d’abord correctement les groupes, les unités expérimentales et le plan d’appariement.",
            [
                "Importez une table longue avec une colonne de condition, ou deux ensembles de fichiers représentant deux groupes.",
                "Choisissez la colonne de condition, puis l’identifiant de l’unité indépendante. Utilisez l’identifiant de l’animal si l’animal est l’unité expérimentale.",
                "Pour des mesures appariées, utilisez le même identifiant dans les deux conditions. Pour des cellules imbriquées dans les animaux, indiquez aussi la sous-unité.",
                "Choisissez une méthode adaptée au plan, sélectionnez les mesures et la correction des comparaisons multiples. Un modèle mixte est disponible pour les données regroupées ou répétées ; gardez l’inférence par bootstrap paramétrique (par défaut), plus fiable que Wald lorsque les animaux sont peu nombreux.",
                "Lisez les estimations, intervalles et p-valeurs corrigées ensemble ; examinez les diagnostics du modèle. Les sweeps ou cellules d’un même animal ne doivent pas être comptés comme des animaux indépendants.",
                "Téléchargez l’archive pour conserver les données utilisées, les résultats, les paramètres et les figures.",
            ],
        ),
        "English": (
            "Beginner guide — Statistical comparisons",
            "Compare measurements by first declaring groups, experimental units, and the pairing structure correctly.",
            [
                "Upload a long-format table with a condition column, or two sets of files representing two groups.",
                "Choose the condition column, then the independent-unit identifier. Use the animal identifier when the animal is the experimental unit.",
                "For paired measurements, use the same identifier in both conditions. For cells nested within animals, also specify the nested unit.",
                "Choose a method that matches the design, select outcomes, and choose a multiple-comparison correction. A mixed model is available for grouped or repeated data; keep the parametric-bootstrap inference (default), which is more reliable than Wald when animals are few.",
                "Interpret estimates, intervals, and adjusted p-values together; inspect model diagnostics. Sweeps or cells from one animal must not be counted as independent animals.",
                "Download the archive to retain the analyzed data, results, settings, and figures.",
            ],
        ),
    },
}


def render_beginner_guide(tool: str, language: str) -> None:
    """Render a concise, localized workflow guide."""
    from ephys_i18n import base_language, localize
    title, introduction, steps = GUIDES[tool][base_language(language)]
    title, introduction = localize(title, language), localize(introduction, language)
    steps = [localize(step, language) for step in steps]
    with st.expander(f"📘 {title}", expanded=False):
        st.write(introduction)
        for index, step in enumerate(steps, start=1):
            st.markdown(f"{index}. {step}")
