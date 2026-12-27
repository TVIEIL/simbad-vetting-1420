![SIMBAD Vetting 1420](assets/banner.jpeg)

# simbad-vetting-1420

Pipeline local modulaire de détection, *vetting* (vérification préalable) et rédaction de rapports d'anomalies pour des observations radioastronomiques sur la raie HI (1420,405 MHz).

## Structure du projet

```text
simbad-vetting-1420/
├── scripts/
│   ├── 01_detect_anomalies.py   # Filtrage statistique robuste (médiane / MAD)
│   ├── 02_classify_simbad.py    # Croisement avec Simbad via astroquery
│   └── 03_generate_report.py    # Génération du rapport Markdown via Ollama
├── data/                        # Ignoré par Git
│   ├── raw/                     # Données brutes d'observation (.csv)
│   ├── quarantine/              # Anomalies isolées et classifiées
│   └── reports/                 # Rapports scientifiques générés (.md)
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
curl -fsSL [https://ollama.com/install.sh](https://ollama.com/install.sh) | sh
```

Télécharger le modèle local (le tag par défaut est quantifié en 4 bits, adapté aux cartes graphiques de 6 Go de VRAM) :

```bash
ollama pull llama3:8b
```

## Utilisation

Placer le fichier d'observation brut dans `data/raw/observation.csv`, puis lancer les trois étapes depuis la racine du projet (avec l'environnement `simbad-vetting` activé) :

```bash
# 1. Isolation des anomalies statistiques (Z-score robuste)
python scripts/01_detect_anomalies.py

# 2. Crossmatch avec le catalogue Simbad
python scripts/02_classify_simbad.py

# 3. Génération du rapport scientifique via Ollama
python scripts/03_generate_report.py
```

Le rapport final est généré dans `data/reports/rapport_scientifique.md`.

## Paramètres à adapter

Selon le format de tes fichiers CSV et ton modèle local :
* `scripts/01_detect_anomalies.py` : `flux_col` et `threshold` (défaut : `3.5`).
* `scripts/02_classify_simbad.py` : `ra_col`, `dec_col` et `radius_arcsec` (défaut : `5`).
* `scripts/03_generate_report.py` : `model` (défaut : `llama3:8b`).
