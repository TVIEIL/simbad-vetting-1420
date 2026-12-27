#!/usr/bin/env bash
set -euo pipefail

echo "=================================================="
echo "  Démarrage du pipeline simbad-vetting-1420"
echo "=================================================="

echo "[1/3] Détection des anomalies..."
python scripts/01_detect_anomalies.py

echo "[2/3] Classification (SIMBAD en cascade + repli local)..."
python scripts/02_classify_simbad.py

echo "[3/3] Génération du rapport scientifique (Ollama)..."
python scripts/03_generate_report.py

echo "=================================================="
echo "  Pipeline terminé avec succès !"
echo "=================================================="
