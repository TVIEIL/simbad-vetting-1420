#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 VIEIL Thierry

import multiprocessing as mp
from pathlib import Path
from astropy import units as u
from astropy.coordinates import SkyCoord
from astroquery.simbad import Simbad
import pandas as pd

# Serveurs SIMBAD reconnus par astroquery 0.4.12 (ordre de priorité)
SIMBAD_SERVERS = [
    "simbad.idia.ac.za",        # Miroir officiel IDIA (Afrique du Sud)
    "simbad.cds.unistra.fr",    # Serveur principal CDS Strasbourg
    "simbad.harvard.edu",       # Miroir officiel CfA Harvard
]

LOCAL_CATALOG_PATH = Path("data/catalogs/local_radio_catalog.csv")


def load_local_catalog(catalog_path=LOCAL_CATALOG_PATH):
    """Charge le catalogue radio local et pré-calcule les coordonnées SkyCoord."""
    df = pd.read_csv(catalog_path)
    coords = SkyCoord(
        ra=df["RA"].values, dec=df["DEC"].values, unit=(u.deg, u.deg)
    )
    return df, coords


def _query_worker(server, ra, dec, radius_arcsec, queue):
    """Exécuté dans un sous-processus isolé pour pouvoir être tué après timeout."""
    try:
        coord = SkyCoord(ra=ra, dec=dec, unit=(u.deg, u.deg))
        simbad_client = Simbad()
        simbad_client.server = server
        result_table = simbad_client.query_region(
            coord, radius=radius_arcsec * u.arcsec
        )
        queue.put(("ok", result_table is not None and len(result_table) > 0))
    except Exception as e:
        queue.put(("error", type(e).__name__))


def classify_source_fallback(coord, local_df, local_coords, radius_arcsec=60):
    """Vérifie la proximité avec le catalogue local de secours (vectorisé)."""
    separations = coord.separation(local_coords)
    min_idx = separations.argmin()
    if separations[min_idx] <= radius_arcsec * u.arcsec:
        match = local_df.iloc[min_idx]
        print(
            f"  [fallback local] Correspondance trouvée : {match['name']} "
            f"({match['type']}, sep={separations[min_idx].arcsec:.1f}\")"
        )
        return True
    return False


def classify_source(
    ra, dec, local_df, local_coords, radius_arcsec=5, timeout=15, force_local=False
):
    """Interroge SIMBAD avec timeout strict, puis bascule définitivement en local si indisponible."""
    coord = SkyCoord(ra=ra, dec=dec, unit=(u.deg, u.deg))

    if not force_local:
        for server in SIMBAD_SERVERS:
            queue = mp.Queue()
            proc = mp.Process(
                target=_query_worker, args=(server, ra, dec, radius_arcsec, queue)
            )
            proc.start()
            proc.join(timeout=timeout)

            if proc.is_alive():
                proc.terminate()
                proc.join()
                print(f"  [alerte] {server} ne répond pas (timeout {timeout}s)")
                continue

            if not queue.empty():
                status, value = queue.get()
                if status == "ok":
                    print(f"  [{server}] Requête réussie")
                    return value, False
                else:
                    print(f"  [alerte] {server} indisponible ({value})")
            else:
                print(f"  [alerte] {server} indisponible (aucune réponse)")

        print("  -> SIMBAD indisponible : bascule définitive sur le catalogue local pour la session")

    is_known = classify_source_fallback(
        coord, local_df, local_coords, radius_arcsec=max(radius_arcsec, 60)
    )
    return is_known, True


def process_quarantine(
    quarantine_path,
    output_path,
    ra_col="RA",
    dec_col="DEC",
    radius_arcsec=5,
):
    local_df, local_coords = load_local_catalog()
    print(f"Catalogue local chargé : {len(local_df)} références ({LOCAL_CATALOG_PATH})")

    df = pd.read_csv(quarantine_path)

    known_sources = []
    force_local = False
    for _, row in df.iterrows():
        is_known, force_local = classify_source(
            row[ra_col],
            row[dec_col],
            local_df,
            local_coords,
            radius_arcsec=radius_arcsec,
            force_local=force_local,
        )
        known_sources.append(is_known)

    df["known_source"] = known_sources

    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_file, index=False)

    print(
        f"Classification terminée. Sources identifiées : "
        f"{sum(known_sources)} / {len(df)} -> {output_file}"
    )


if __name__ == "__main__":
    process_quarantine(
        quarantine_path="data/quarantine/quarantine.csv",
        output_path="data/quarantine/classified_anomalies.csv",
        ra_col="RA",
        dec_col="DEC",
        radius_arcsec=5,
    )
