# api/services/ai_triage.py
import os
import pandas as pd
from sentence_transformers import SentenceTransformer, util
from django.conf import settings

CSV_PATH = os.path.join(
    settings.BASE_DIR,
    "data",
    "Feuille-de-calcul-sans-titre.csv",  
)

df = pd.read_csv(CSV_PATH)

model = SentenceTransformer("all-MiniLM-L6-v2")
symptom_embeddings = model.encode(df["Symptoms"].tolist(), convert_to_tensor=True)


def predict_top3_diseases(
    symptoms: str,
    age: int | None = None,
    sex: str | None = None,
    top_k: int = 3,
):
    """
    Retourne une liste de dictionnaires :
    {
      "disease": ...,
      "specialty": ...,
      "severity": ...,
      "treatment": ...,
      "at_risk_age": ...,
      "cause": ...,
      "confidence": float,
    }
    """
    user_text = symptoms

    user_embedding = model.encode(user_text, convert_to_tensor=True)
    similarities = util.cos_sim(user_embedding, symptom_embeddings)[0]

    top_k = min(top_k, len(df))
    top_idx = similarities.topk(k=top_k).indices.tolist()

    results = []
    for idx in top_idx:
        row = df.iloc[idx]
        score = similarities[idx].item()

        results.append(
            {
                "disease": row["Disease"],
                "specialty": row["Specialty"],
                "severity": row["Severity"],
                "treatment": row["Treatment"],
                "at_risk_age": row["At-risk age"],
                "cause": row["Cause"],
                "confidence": round(float(score), 4),
            }
        )

    return results
