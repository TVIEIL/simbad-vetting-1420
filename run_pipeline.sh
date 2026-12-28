#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 VIEIL Thierry


set -euo pipefail

mkdir -p data/raw data/catalogs data/quarantine data/reports

echo "=================================================="
echo "  Démarrage du pipeline simbad-vetting-1420"
echo "=================================================="

echo "[0/3] Préparation des données Watcher-1420..."
python scripts/00_prepare_watcher_csv.py

echo "[1/3] Détection des anomalies..."
python scripts/01_detect_anomalies.py

echo "[2/3] Classification (SIMBAD en cascade + repli local)..."
python scripts/02_classify_simbad.py

echo "[3/3] Génération du rapport scientifique (Ollama)..."
python scripts/03_generate_report.py

echo "=================================================="
echo "  Pipeline terminé avec succès !"
echo "=================================================="
