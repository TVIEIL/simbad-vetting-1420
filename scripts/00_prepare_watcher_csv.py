#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 VIEIL Thierry

import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from astropy.time import Time
from astropy.coordinates import EarthLocation, AltAz, SkyCoord
import astropy.units as u

# --- Paramètres de la station (à ajuster si besoin) ---
OBS_LAT = 49.070      # Latitude en degrés (Nord)
OBS_LON = 2.310       # Longitude en degrés (Est)
OBS_HEIGHT = 120.0    # Altitude en mètres
AZ_DEG = 245.0        # Azimut fixe de la parabole (degrés)
ALT_DEG = 30.0        # Élévation fixe de la parabole (degrés)

RAW_DIR = Path("data/raw")
OUTPUT_CSV = RAW_DIR / "watcher_prepared.csv"


def select_csv_file() -> Path:
    """Mini explorateur interactif des fichiers CSV dans data/raw/."""
    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Dossier introuvable : {RAW_DIR}")

    candidates = sorted(
        f for f in RAW_DIR.glob("*.csv")
        if f.name != OUTPUT_CSV.name
    )

    if not candidates:
        raise FileNotFoundError(f"Aucun fichier CSV brut trouvé dans {RAW_DIR}/")

    print("\n=== Sélection du fichier d'acquisition (data/raw/) ===")
    for idx, f in enumerate(candidates, start=1):
        size_kb = f.stat().st_size / 1024
        print(f"  [{idx}] {f.name} ({size_kb:.1f} Ko)")

    if len(candidates) == 1:
        print(f"-> Sélection automatique du seul fichier disponible : {candidates[0].name}\n")
        return candidates[0]

    while True:
        choice = input(f"\nNuméro du fichier à traiter [1-{len(candidates)}] : ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(candidates):
            selected = candidates[int(choice) - 1]
            print(f"-> Fichier sélectionné : {selected.name}\n")
            return selected
        print("Choix invalide, réessaie.")


def main():
    if len(sys.argv) > 1 and sys.argv[1].strip():
        input_csv = Path(sys.argv[1])
    else:
        input_csv = select_csv_file()

    if not input_csv.exists():
        raise FileNotFoundError(f"Fichier introuvable : {input_csv}")

    df = pd.read_csv(input_csv, comment="#")
    freq_cols = [c for c in df.columns if c.endswith("_MHz")]
    if not freq_cols:
        raise ValueError("Aucune colonne de fréquence (*_MHz) trouvée.")

    freqs = np.array([float(c.replace("_MHz", "")) for c in freq_cols])
    spectra = df[freq_cols].to_numpy(dtype=float)

    # Fenêtre centrée sur la raie HI (1420.405 MHz ± 0.15 MHz)
    hi_mask = np.abs(freqs - 1420.405) <= 0.15
    if not np.any(hi_mask):
        hi_mask = np.ones_like(freqs, dtype=bool)

    # Calcul RA / DEC pour chaque timestamp UTC
    location = EarthLocation(lat=OBS_LAT * u.deg, lon=OBS_LON * u.deg, height=OBS_HEIGHT * u.m)
    times = Time(df["timestamp_utc"].tolist(), format="isot", scale="utc")
    altaz_frame = AltAz(obstime=times, location=location)
    sky = SkyCoord(az=AZ_DEG * u.deg, alt=ALT_DEG * u.deg, frame=altaz_frame).icrs

    # Indicateurs de signal par intégration
    baseline = np.median(spectra, axis=1)
    peak_hi = np.max(spectra[:, hi_mask], axis=1)
    mean_hi = np.mean(spectra[:, hi_mask], axis=1)
    excess_db = peak_hi - baseline

    out = pd.DataFrame({
        "timestamp_utc": df["timestamp_utc"],
        "integration_index": df["integration_index"],
        "RA": np.round(sky.ra.deg, 5),
        "DEC": np.round(sky.dec.deg, 5),
        "baseline_db": np.round(baseline, 4),
        "mean_hi_db": np.round(mean_hi, 4),
        "peak_hi_db": np.round(peak_hi, 4),
        "signal_excess_db": np.round(excess_db, 4),
    })

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUTPUT_CSV, index=False)
    print(f"Conversion terminée : {len(out)} intégrations -> {OUTPUT_CSV}")
    print(f"Plage RA  : {out['RA'].min():.3f}° -> {out['RA'].max():.3f}°")
    print(f"Plage DEC : {out['DEC'].min():.3f}° -> {out['DEC'].max():.3f}°")
    print(f"Excès max : {out['signal_excess_db'].max():.4f} dB")


if __name__ == "__main__":
    main()
