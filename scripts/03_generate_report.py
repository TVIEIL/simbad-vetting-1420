#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 VIEIL Thierry

import os
import pandas as pd
import ollama


def generate_report(
    classified_path="data/quarantine/classified_anomalies.csv",
    output_path="data/reports/rapport_scientifique.md",
    model="llama3:8b",
):
    df = pd.read_csv(classified_path)

    known_df = df[df["known_source"] == True]
    unknown_df = df[df["known_source"] == False]

    n_known = len(known_df)
    n_unknown = len(unknown_df)

    known_text = (
        known_df.to_csv(index=False).strip()
        if not known_df.empty
        else "Aucune source connue."
    )
    unknown_text = (
        unknown_df.to_csv(index=False).strip()
        if not unknown_df.empty
        else "Aucun candidat inconnu."
    )

    prompt = f"""Tu es un assistant scientifique en radioastronomie (raie HI 21 cm à 1420.405 MHz).
Rédige un rapport structuré en Markdown UNIQUEMENT en français à partir des données exactes ci-dessous.

RÈGLES STRICTES :
1. Utilise EXCLUSIVEMENT les valeurs présentes dans les deux tableaux CSV ci-dessous.
2. N'invente AUCUNE coordonnée, distance, vitesse radiale, unité ou référence externe.
3. Respecte EXACTEMENT ces comptages : il y a {n_known} source(s) connue(s) et {n_unknown} candidat(s) inconnu(s).
4. Si une information n'est pas dans les données, indique simplement qu'elle n'est pas disponible.
5. Structure obligatoire :
   - Titre et résumé bref
   - Inventaire des sources connues écartées (reproduis exactement leurs coordonnées et flux)
   - Analyse des candidats inconnus (reproduis exactement leurs coordonnées, fréquence, horodatage et flux)
   - Recommandations prudentes de suivi (vérification RFI, nouvelle observation, croisement de catalogues)

--- SOURCES CONNUES ({n_known}) ---
{known_text}

--- CANDIDATS INCONNUS ({n_unknown}) ---
{unknown_text}
"""

    response = ollama.chat(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        options={"temperature": 0.1},
    )

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(response["message"]["content"])

    print(f"Rapport généré et sauvegardé dans : {output_path}")


if __name__ == "__main__":
    generate_report()
