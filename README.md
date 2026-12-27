![SIMBAD Vetting 1420](assets/banner.jpeg)

# simbad-vetting-1420

Pipeline local modulaire de détection, *vetting* (vérification préalable) et rédaction de rapports d'anomalies pour des observations radioastronomiques sur la raie HI (1420,405 MHz).

## Structure du projet

```text
simbad-vetting-1420/
├── scripts/
│   ├── 00_prepare_watcher_csv.py   # Sélecteur CSV interactif et calcul RA/DEC (AZ=245°, ALT=30°)
│   ├── 01_detect_anomalies.py      # Filtrage statistique robuste (médiane / MAD, seuil auto)
│   ├── 02_classify_simbad.py       # Croisement SIMBAD en cascade + circuit breaker local
│   ├── 03_generate_report.py       # Génération du rapport Markdown via Ollama
│   └── build_local_catalog_5000.py # Génération/extension du catalogue radio local (VizieR NVSS)
├── data/                           # Ignoré par Git (sauf fichiers déjà suivis)
│   ├── raw/                        # Données brutes d'observation (.csv) et watcher_prepared.csv
│   ├── catalogs/                   # Catalogue radio local de secours (5 000 sources NVSS 1,4 GHz)
│   ├── quarantine/                 # Anomalies isolées et classifiées
│   └── reports/                    # Rapports scientifiques générés (.md)
├── run_pipeline.sh                 # Orchestration complète du pipeline
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

### 1. Environnement Miniconda3

Créer et activer un environnement dédié (Python 3.11) :

```bash
conda create -n simbad-vetting python=3.11 -y
conda activate simbad-vetting
```

Isoler l'environnement des paquets Python utilisateur (`~/.local/lib`) pour éviter les conflits de dépendances :

```bash
conda env config vars set PYTHONNOUSERSITE=1
conda deactivate
conda activate simbad-vetting
```

Installer les dépendances Python :

```bash
pip install -r requirements.txt
```

### 2. Ollama (LLM local)

Installer Ollama sous Linux :

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Télécharger le modèle local (le tag par défaut est quantifié en 4 bits, adapté aux cartes graphiques de 6 Go de VRAM) :

```bash
ollama pull llama3:8b
```

## Utilisation

### Mode automatisé (recommandé)

Placer un ou plusieurs fichiers CSV bruts dans `data/raw/`, puis lancer le pipeline depuis la racine du projet (avec l'environnement `simbad-vetting` activé) :

```bash
# Mode interactif : ouvre le sélecteur de fichier CSV dans data/raw/
./run_pipeline.sh

# Ou en passant directement le chemin d'un fichier
./run_pipeline.sh data/raw/mon_observation.csv
```

### Reconstruire ou étendre le catalogue local (optionnel)

Le catalogue local (`data/catalogs/local_radio_catalog.csv`) contient 5 000 références issues du catalogue radio NVSS à 1,4 GHz (`VIII/65/nvss` via VizieR). Pour le régénérer :

```bash
python scripts/build_local_catalog_5000.py
```

### Exécution étape par étape

```bash
# 0. Préparation des données Watcher-1420 et calcul des coordonnées RA/DEC
python scripts/00_prepare_watcher_csv.py

# 1. Isolation des anomalies positives (Z-score robuste, seuil automatique)
python scripts/01_detect_anomalies.py

# 2. Classification SIMBAD en cascade avec bascule définitive en local si hors ligne
python scripts/02_classify_simbad.py

# 3. Génération du rapport scientifique via Ollama
python scripts/03_generate_report.py
```

Le rapport final est généré dans `data/reports/rapport_scientifique.md`.

## Paramètres à adapter

Selon ta station d'observation et ton modèle local :
* `scripts/00_prepare_watcher_csv.py` : `OBS_LAT`, `OBS_LON`, `OBS_HEIGHT`, `AZ_DEG` (`245.0°`) et `ALT_DEG` (`30.0°`).
* `scripts/01_detect_anomalies.py` : `flux_col` (`signal_excess_db`) et `threshold` (`"auto"`, 96e percentile borné entre `1.0` et `3.5`).
* `scripts/02_classify_simbad.py` : `ra_col`, `dec_col`, `radius_arcsec` (défaut : `5`, repli local à `60`). En cas d'échec des 3 miroirs SIMBAD, le script bascule définitivement sur le catalogue local pour le reste de la session.
* `scripts/03_generate_report.py` : `model` (défaut : `llama3:8b`).
