from pathlib import Path
import numpy as np
import pandas as pd


def detect_anomalies(data, threshold=3.5):
    """Isole les anomalies via le Z-score robuste (médiane et MAD)."""
    median = np.median(data)
    mad = np.median(np.abs(data - median))

    # Éviter une division par zéro si le signal est plat
    if mad == 0:
        return np.zeros_like(data, dtype=bool)

    robust_z_score = 0.6745 * np.abs(data - median) / mad
    return robust_z_score > threshold


def process_observation(filepath, output_path, flux_col="flux", threshold=3.5):
    df = pd.read_csv(filepath)

    anomalies = detect_anomalies(df[flux_col].values, threshold=threshold)

    quarantine_df = df[anomalies]
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    quarantine_df.to_csv(output_file, index=False)

    print(f"Anomalies isolées : {len(quarantine_df)} -> {output_file}")


if __name__ == "__main__":
    process_observation(
        filepath="data/raw/observation.csv",
        output_path="data/quarantine/quarantine.csv",
        flux_col="flux",      # À adapter selon le nom réel de la colonne
        threshold=3.5,
    )

