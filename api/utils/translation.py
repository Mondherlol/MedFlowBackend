# api/utils/translation.py

from googletrans import Translator
from typing import Dict,List

translator = Translator()


def translate_text(text: str, dest: str = "fr") -> str:
    """
    Traduit une chaîne simple vers la langue dest (par défaut: français).
    """
    if not text:
        return text
    try:
        result = translator.translate(text, dest=dest)
        return result.text
    except Exception:
        # En cas d'erreur, on renvoie le texte original pour ne pas casser l'API
        return text


def translate_results_if_needed(results: List[Dict], lang: str = "fr") -> List[Dict]:
    """
    Traduit les champs textuels d'un résultat de triage IA.
    On NE touche PAS à 'confidence' ni à 'doctors'.
    """

    translated = []
    for r in results:
        r_copy = r.copy()
        r_copy["disease"] = translate_text(r_copy.get("disease", ""), lang)
        r_copy["specialty"] = translate_text(r_copy.get("specialty", ""), lang)
        r_copy["severity"] = translate_text(r_copy.get("severity", ""), lang)
        r_copy["treatment"] = translate_text(r_copy.get("treatment", ""), lang)
        r_copy["at_risk_age"] = translate_text(r_copy.get("at_risk_age", ""), lang)
        r_copy["cause"] = translate_text(r_copy.get("cause", ""), lang)
        # les docteurs restent des objets Doctor, pas des dicts
        translated.append(r_copy)

    return translated
