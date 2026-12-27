from pathlib import Path
import ollama  # Nécessite qu'Ollama tourne en local
import pandas as pd


def generate_report(classified_path, output_report_path, model="llama3:8b"):
    df = pd.read_csv(classified_path)

    total_anomalies = len(df)
    known_count = int(df["known_source"].sum())
    unknown_count = total_anomalies - known_count

    unknown_df = df[~df["known_source"]]
    unknown_table = (
        unknown_df.to_string(index=False)
        if not unknown_df.empty
        else "Aucun candidat inconnu détecté."
    )

    prompt = f"""
Tu es un astronome expert. Analyse les données suivantes issues de l'observation radio à 1420 MHz.

Résumé de la détection :
- Total des anomalies isolées : {total_anomalies}
- Sources déjà répertoriées (Simbad) : {known_count}
- Candidats inconnus à inspecter : {unknown_count}

Données brutes des anomalies candidates :
{unknown_table}

Rédige un rapport scientifique formel structuré comme suit :
1. Méthodologie de filtrage et classification
2. Inventaire des sources connues écartées
3. Analyse détaillée des candidats inconnus (coordonnées, décalage Doppler, vitesse radiale)
4. Conclusion et recommandations d'observation de suivi
"""

    response = ollama.chat(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )

    output_file = Path(output_report_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(response["message"]["content"], encoding="utf-8")

    print(f"Rapport généré et sauvegardé dans : {output_file}")


if __name__ == "__main__":
    generate_report(
        classified_path="data/quarantine/classified_anomalies.csv",
        output_report_path="data/reports/rapport_scientifique.md",
        model="llama3:8b",    # À adapter au tag exact de ton modèle Ollama
    )

