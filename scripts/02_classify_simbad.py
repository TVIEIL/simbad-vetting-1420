from pathlib import Path
from astropy import units as u
from astropy.coordinates import SkyCoord
from astroquery.simbad import Simbad
import pandas as pd

# Serveurs SIMBAD testés dans l'ordre de priorité
SIMBAD_SERVERS = [
    "simbad.cds.unistra.fr",    # Serveur principal CDS Strasbourg
    "simbad.cfa.harvard.edu",   # Miroir officiel CfA Harvard
]

# Catalogue local de secours si tous les serveurs SIMBAD sont indisponibles
FALLBACK_SOURCES = [
    ("Cyg A", 299.8681, 40.7339),
    ("Cas A", 350.8500, 58.8150),
    ("M31", 10.6847, 41.2687),
    ("Tau A (Crab)", 83.6331, 22.0145),
    ("Vir A (M87)", 187.7059, 12.3911),
]


def classify_source_fallback(coord, radius_arcsec=60):
    """Vérifie la proximité avec le catalogue local de secours."""
    for name, ref_ra, ref_dec in FALLBACK_SOURCES:
        ref_coord = SkyCoord(ra=ref_ra, dec=ref_dec, unit=(u.deg, u.deg))
        if coord.separation(ref_coord) <= radius_arcsec * u.arcsec:
            print(f"  [fallback local] Correspondance trouvée : {name}")
            return True
    return False


def classify_source(ra, dec, radius_arcsec=5):
    """Interroge les serveurs SIMBAD en cascade, avec repli local en dernier recours."""
    coord = SkyCoord(ra=ra, dec=dec, unit=(u.deg, u.deg))

    for server in SIMBAD_SERVERS:
        try:
            simbad_client = Simbad()
            simbad_client.server = server
            result_table = simbad_client.query_region(
                coord, radius=radius_arcsec * u.arcsec
            )
            print(f"  [{server}] Requête réussie")
            return result_table is not None and len(result_table) > 0
        except Exception as e:
            print(f"  [alerte] {server} indisponible ({type(e).__name__})")

    print("  -> Repli sur le catalogue local")
    return classify_source_fallback(coord, radius_arcsec=max(radius_arcsec, 60))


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
