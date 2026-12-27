from pathlib import Path
from astropy import units as u
from astropy.coordinates import SkyCoord
from astroquery.simbad import Simbad
import pandas as pd


def classify_source(ra, dec, radius_arcsec=5):
    """Interroge la base Simbad autour des coordonnées (RA, DEC) en degrés."""
    coord = SkyCoord(ra=ra, dec=dec, unit=(u.deg, u.deg))
    result_table = Simbad.query_region(
        coord, radius=radius_arcsec * u.arcsec
    )
    return result_table is not None


def process_quarantine(
    quarantine_path,
    output_path,
    ra_col="RA",
    dec_col="DEC",
    radius_arcsec=5,
):
    df = pd.read_csv(quarantine_path)

    known_sources = []
    for _, row in df.iterrows():
        is_known = classify_source(
            row[ra_col], row[dec_col], radius_arcsec=radius_arcsec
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
        ra_col="RA",          # À adapter selon le nom réel des colonnes
        dec_col="DEC",
        radius_arcsec=5,
    )

