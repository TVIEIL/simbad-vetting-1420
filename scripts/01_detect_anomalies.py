#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 VIEIL Thierry

from pathlib import Path
import numpy as np
import pandas as pd


def compute_robust_z(data):
    """Calcule le Z-score robuste unilatéral positif (médiane et MAD)."""
    median = np.median(data)
    mad = np.median(np.abs(data - median))
    if mad == 0:
        return np.zeros_like(data, dtype=float), median, mad
    z = 0.6745 * (data - median) / mad
    return z, median, mad


def detect_anomalies(data, threshold="auto"):
    """Isole uniquement les anomalies POSITIVES via Z-score robuste (seuil auto ou fixe)."""
    z, median, mad = compute_robust_z(data)
    if mad == 0:
        return np.zeros_like(data, dtype=bool), 0.0, median, mad

    if threshold == "auto":
        # Seuil adaptatif : 96e percentile des Z-scores positifs, borné entre 1.0 et 3.5
        auto_thr = float(np.percentile(z, 96))
        used_threshold = float(np.clip(auto_thr, 1.0, 3.5))
    else:
        used_threshold = float(threshold)

    return z > used_threshold, used_threshold, median, mad


def process_observation(filepath, output_path, flux_col="signal_excess_db", threshold="auto"):
    df = pd.read_csv(filepath)

    if flux_col not in df.columns:
        raise ValueError(f"Colonne '{flux_col}' absente de {filepath}. Colonnes : {list(df.columns)}")

    # Ignorer la toute première intégration (stabilisation SDR/LNA)
    if "integration_index" in df.columns:
        df = df[df["integration_index"] > 1].copy()

    anomalies, used_thr, med, mad = detect_anomalies(df[flux_col].values, threshold=threshold)

    quarantine_df = df[anomalies].copy()
    if "flux" not in quarantine_df.columns:
        quarantine_df["flux"] = quarantine_df[flux_col]

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    quarantine_df.to_csv(output_file, index=False)

    print(
        f"Stats signal : médiane={med:.4f} dB, MAD={mad:.4f} dB | "
        f"Seuil auto retenu : Z > {used_thr:.3f}"
    )
    print(f"Anomalies positives isolées : {len(quarantine_df)} -> {output_file}")


if __name__ == "__main__":
    process_observation(
        filepath="data/raw/watcher_prepared.csv",
        output_path="data/quarantine/quarantine.csv",
        flux_col="signal_excess_db",
        threshold="auto",
    )
