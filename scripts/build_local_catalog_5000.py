#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 VIEIL Thierry

"""Construit un catalogue radio local étendu (5 000 sources) depuis VizieR (NVSS 1.4 GHz)."""
from pathlib import Path
import pandas as pd
from astroquery.vizier import Vizier
from astropy.coordinates import SkyCoord
import astropy.units as u

TARGET_COUNT = 5000
CATALOG_PATH = Path("data/catalogs/local_radio_catalog.csv")

VIZIER_MIRRORS = [
    "vizier.cfa.harvard.edu",
    "vizier.nao.ac.jp",
    "vizier.ast.cam.ac.uk",
    "vizier.cds.unistra.fr",
]


def load_existing(path: Path) -> pd.DataFrame:
    if path.exists():
        df = pd.read_csv(path)
        print(f"Catalogue existant chargé : {len(df)} sources ({path})")
        return df[["name", "RA", "DEC", "type"]].copy()
    return pd.DataFrame(columns=["name", "RA", "DEC", "type"])


def fetch_vizier_nvss(limit: int = 6000) -> pd.DataFrame:
    """Récupère les sources radio à 1.4 GHz depuis NVSS (VIII/65/nvss) via VizieR."""
    for mirror in VIZIER_MIRRORS:
        try:
            print(f"Tentative sur {mirror} (NVSS VIII/65/nvss)...")
            v = Vizier(
                columns=["NVSS", "RAJ2000", "DEJ2000", "S1.4"],
                row_limit=limit,
                vizier_server=mirror,
            )
            v.TIMEOUT = 45
            tables = v.get_catalogs("VIII/65/nvss")
            if not tables:
                print(f"  [alerte] aucune table retournée par {mirror}")
                continue

            tbl = tables[0].to_pandas()
            print(f"  -> Lignes brutes reçues : {len(tbl)} | Colonnes : {list(tbl.columns)}")

            # Conversion robuste des coordonnées (degrés décimaux ou sexagésimal)
            ra_raw = tbl["RAJ2000"]
            dec_raw = tbl["DEJ2000"]
            if pd.api.types.is_numeric_dtype(ra_raw):
                ra_deg = ra_raw.astype(float)
                dec_deg = dec_raw.astype(float)
            else:
                coords = SkyCoord(
                    ra=ra_raw.astype(str).tolist(),
                    dec=dec_raw.astype(str).tolist(),
                    unit=(u.hourangle, u.deg),
                    frame="icrs",
                )
                ra_deg = coords.ra.deg
                dec_deg = coords.dec.deg

            out = pd.DataFrame({
                "name": "NVSS J" + tbl["NVSS"].astype(str).str.strip(),
                "RA": pd.Series(ra_deg).round(4),
                "DEC": pd.Series(dec_deg).round(4),
                "type": "Radio Source (1.4 GHz)",
            }).dropna(subset=["RA", "DEC"])

            print(f"  -> Succès sur {mirror} : {len(out)} sources converties")
            if len(out) > 0:
                return out

        except Exception as exc:
            print(f"  [alerte] {mirror} indisponible ({type(exc).__name__}: {exc})")

    raise RuntimeError("Impossible de récupérer les sources depuis VizieR.")


def main():
    existing = load_existing(CATALOG_PATH)
    fetched = fetch_vizier_nvss(limit=TARGET_COUNT + 1000)

    if len(fetched) == 0:
        print("Aucune nouvelle source ajoutée, fichier existant conservé.")
        return

    combined = pd.concat([existing, fetched], ignore_index=True)

    # Déduplication sur le nom puis sur la position arrondie (0.01°)
    combined["ra_round"] = combined["RA"].round(2)
    combined["dec_round"] = combined["DEC"].round(2)
    combined = combined.drop_duplicates(subset=["name"], keep="first")
    combined = combined.drop_duplicates(subset=["ra_round", "dec_round"], keep="first")
    combined = combined.drop(columns=["ra_round", "dec_round"])

    final_df = combined.head(TARGET_COUNT).copy()
    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    final_df.to_csv(CATALOG_PATH, index=False)

    print(f"Catalogue local mis à jour : {len(final_df)} sources -> {CATALOG_PATH}")


if __name__ == "__main__":
    main()
