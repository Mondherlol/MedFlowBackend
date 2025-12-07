import csv
import json
import re
from pathlib import Path

INPUT = Path(__file__).resolve().parents[1] / "data" / "Feuille-de-calcul-sans-titre.csv"
OUTPUT = Path(__file__).resolve().parents[1] / "data" / "symptomes.csv"

# PARTS_NAMES values (only labels) from user's list
PARTS_NAMES = {
    "PouceGauche": "Pouce gauche",
    "IndexGauche001": "Index Gauche",
    "MajeuGauche": "Majeur gauche",
    "AnnulaireGauche": "Annulaire gauche",
    "OriculaireGauche001": "Auriculaire gauche (petit doigt)",
    "MainGauche": "Main gauche",
    "PoignéeGauche": "Poignet gauche",
    "CoudeGauche": "Coude gauche",
    "AvantBrasGauche": "Avant-bras gauche",
    "CreuCoudeGauche": "Creux du coude gauche",
    "EpauleGauche": "Épaule gauche",
    "BrasGauche": "Bras gauche",
    "AisselleGauche": "Aisselle gauche",
    "OreilleGauche": "Oreille gauche",
    "Bouche": "Bouche",
    "Nez": "Nez",
    "TempeGauche": "Tempe gauche",
    "DessusdeCraneGauche": "Dessus du crâne gauche",
    "ArriereCraneGauche": "Arrière du crâne gauche",
    "JoueGauche": "Joue gauche",
    "Pecs": "Pectoraux / Poitrine",
    "Pubis": "Pubis",
    "Fesse": "Fesse",
    "CuisseGauche": "Cuisse gauche",
    "HancheGauche": "Hanche gauche",
    "VentreGauche": "Ventre gauche",
    "GenouxGauche": "Genou gauche",
    "JambeGauche": "Jambe gauche",
    "OrteilGauche": "Orteil gauche",
    "PiedGauche": "Pied gauche",
    "TalonGauche": "Talon gauche",
    "ChevilleGauche": "Cheville gauche",
    "VentreDroit": "Ventre droit",
    "TempeDroit": "Tempe droit",
    "TalonDroit": "Talon droit",
    "PouceDroit": "Pouce droit",
    "PoignéeDroit": "Poignet droit",
    "PiedDroit": "Pied droit",
    "OrteilDroit": "Orteil droit",
    "OriculaireDroit": "Auriculaire droit (petit doigt)",
    "OreilleDroit": "Oreille droite",
    "OeilDroit": "Œil droit",
    "Nuque": "Nuque",
    "MajeuDroit": "Majeur droit",
    "MainDroit": "Main droite",
    "Machoire": "Mâchoire",
    "JoueDroit": "Joue droite",
    "JambeDroit": "Jambe droite",
    "IndexDroit": "Index droit",
    "HautDos": "Haut du dos",
    "HancheDroit": "Hanche droite",
    "GenouxDroit": "Genou droit",
    "EpauleDroit": "Épaule droite",
    "DessusdeCraneDroit": "Dessus du crâne droit",
    "CuisseDroit": "Cuisse droite",
    "CreuCoudeDroit": "Creux du coude droit",
    "Cou": "Cou",
    "CoudeDroit": "Coude droit",
    "ChevilleDroit": "Cheville droite",
    "BrasDroit": "Bras droit",
    "BasDos": "Bas du dos",
    "AvantBrasDroit": "Avant-bras droit",
    "ArriereCraneDroit": "Arrière du crâne droit",
    "AnnulaireDroit": "Annulaire droit",
    "AisselleDroit": "Aisselle droite",
    "Abdos": "Abdominaux",
    "OeilGauche": "Œil gauche",
    "CageThoracique": "Cage thoracique",
}

# Pre-built lists for convenience (values only)
HEAD_PARTS = [
    PARTS_NAMES[k] for k in (
        "TempeDroit",
        "TempeGauche",
        "ArriereCraneDroit",
        "ArriereCraneGauche",
        "DessusdeCraneDroit",
        "DessusdeCraneGauche",
    )
]

EYE_PARTS = [PARTS_NAMES[k] for k in ("OeilGauche", "OeilDroit") if k in PARTS_NAMES]
EAR_PARTS = [PARTS_NAMES[k] for k in ("OreilleGauche", "OreilleDroit") if k in PARTS_NAMES]
CHEST_PART = [PARTS_NAMES["Pecs"]]
ABDOMEN_PARTS = [PARTS_NAMES[k] for k in ("VentreGauche", "VentreDroit", "Abdos") if k in PARTS_NAMES]
BACK_PARTS = [PARTS_NAMES[k] for k in ("HautDos", "BasDos") if k in PARTS_NAMES]
NECK_PART = [PARTS_NAMES["Cou" ]]

LIMB_PARTS = {
    "arm": [PARTS_NAMES[k] for k in ("BrasGauche", "BrasDroit") if k in PARTS_NAMES],
    "hand": [PARTS_NAMES[k] for k in ("MainGauche", "MainDroit") if k in PARTS_NAMES],
    "wrist": [PARTS_NAMES[k] for k in ("PoignéeGauche", "PoignéeDroit") if k in PARTS_NAMES],
    "elbow": [PARTS_NAMES[k] for k in ("CoudeGauche", "CoudeDroit") if k in PARTS_NAMES],
    "forearm": [PARTS_NAMES[k] for k in ("AvantBrasGauche", "AvantBrasDroit") if k in PARTS_NAMES],
    "shoulder": [PARTS_NAMES[k] for k in ("EpauleGauche", "EpauleDroit") if k in PARTS_NAMES],
    "knee": [PARTS_NAMES[k] for k in ("GenouxGauche", "GenouxDroit") if k in PARTS_NAMES],
    "leg": [PARTS_NAMES[k] for k in ("JambeGauche", "JambeDroit") if k in PARTS_NAMES],
    "hip": [PARTS_NAMES[k] for k in ("HancheGauche", "HancheDroit") if k in PARTS_NAMES],
    "foot": [PARTS_NAMES[k] for k in ("PiedGauche", "PiedDroit") if k in PARTS_NAMES],
    "ankle": [PARTS_NAMES[k] for k in ("ChevilleGauche", "ChevilleDroit") if k in PARTS_NAMES],
    "toe": [PARTS_NAMES[k] for k in ("OrteilGauche", "OrteilDroit") if k in PARTS_NAMES],
    "heel": [PARTS_NAMES[k] for k in ("TalonGauche", "TalonDroit") if k in PARTS_NAMES],
}

# Simple translation map for common symptom tokens
TOKEN_TRANSLATIONS = {
    "fever": "fièvre",
    "cough": "toux",
    "dry cough": "toux sèche",
    "fatigue": "fatigue",
    "body aches": "douleurs corporelles",
    "headache": "maux de tête",
    "dizziness": "vertiges",
    "nausea": "nausée",
    "shortness of breath": "essoufflement",
    "chest pain": "douleur thoracique",
    "sore throat": "mal de gorge",
    "loss of smell": "perte d'odorat",
    "loss of appetite": "perte d'appétit",
    "vomiting": "vomissements",
    "abdominal pain": "douleur abdominale",
    "rash": "éruption cutanée",
    "itching": "démangeaisons",
    "swelling": "gonflement",
    "joint pain": "douleur articulaire",
    "blurred vision": "vision floue",
    "vision problems": "problèmes de vision",
    "pain": "douleur",
    "seizures": "convulsions",
    "fatigue": "fatigue",
}

STOPWORDS = set(["and", "or", "of", "the", "with", ";", "", "if", "severe", "mild", "moderate"])

def normalize(s: str) -> str:
    s = s.strip()
    s = re.sub(r"\s+", " ", s)
    return s

def split_symptoms(cell: str):
    # split on semicolon primarily, also on ',' when appropriate
    parts = re.split(r";|,", cell)
    out = [normalize(p) for p in parts if normalize(p)]
    return out

def translate_symptom(sym: str) -> str:
    s = sym.lower()
    # check phrase-level translations first
    for phrase, tr in TOKEN_TRANSLATIONS.items():
        if phrase in s:
            return tr
    # else translate by tokens
    tokens = re.findall(r"[a-zA-ZÀ-ÿ'-]+", s)
    tr_tokens = []
    for t in tokens:
        if t in TOKEN_TRANSLATIONS:
            tr_tokens.append(TOKEN_TRANSLATIONS[t])
        else:
            tr_tokens.append(t)
    return " ".join(tr_tokens) if tr_tokens else sym

def detect_body_parts(sym: str):
    s = sym.lower()
    parts = set()

    # Head / headache
    if any(k in s for k in ("headache", "headache", "head", "migraine", "temple", "crâne", "cranial", "scalp", "tempe", "head")):
        parts.update(HEAD_PARTS)

    if "eye" in s or "vision" in s or "blurred" in s or "sight" in s or "œil" in s:
        parts.update(EYE_PARTS)

    if "ear" in s or "hearing" in s or "otal" in s:
        parts.update(EAR_PARTS)

    if any(k in s for k in ("chest", "thoracic", "cough", "breath", "breathing", "shortness of breath", "dyspnea")):
        parts.update(CHEST_PART)

    if any(k in s for k in ("stomach", "abdominal", "belly", "nausea", "vomit", "diarrhea", "reflux")):
        parts.update(ABDOMEN_PARTS)

    if any(k in s for k in ("back", "spine", "dorsal")):
        parts.update(BACK_PARTS)

    if any(k in s for k in ("neck", "nuque", "throat", "gorge")):
        parts.update(NECK_PART)

    # limbs
    for key, labels in LIMB_PARTS.items():
        if key in s or key + " pain" in s or (key == "arm" and "arm" in s):
            parts.update(labels)

    # specific keywords
    if "knee" in s or "knees" in s:
        parts.update(LIMB_PARTS.get("knee", []))
    if "foot" in s or "feet" in s or "toe" in s:
        parts.update(LIMB_PARTS.get("foot", []))
    if "ankle" in s:
        parts.update(LIMB_PARTS.get("ankle", []))
    if "shoulder" in s:
        parts.update(LIMB_PARTS.get("shoulder", []))
    if "hip" in s:
        parts.update(LIMB_PARTS.get("hip", []))
    if "jaw" in s or "mâchoire" in s or "jaw" in s:
        parts.add(PARTS_NAMES.get("Machoire"))

    # return list (sorted for determinism)
    return sorted([p for p in parts if p])

def keywords_from_symptom(sym: str):
    s = sym.lower()
    tokens = re.findall(r"[a-zA-ZÀ-ÿ'-]+", s)
    toks = [t for t in tokens if t not in STOPWORDS]
    uniq = []
    for t in toks:
        if t not in uniq:
            uniq.append(t)

    # also add some French equivalents for common tokens
    added = []
    for t in uniq:
        if t in TOKEN_TRANSLATIONS:
            tr = TOKEN_TRANSLATIONS[t]
            if tr not in added:
                added.append(tr)

    kws = uniq + added
    return kws

def main():
    if not INPUT.exists():
        print(f"Input file not found: {INPUT}")
        return

    symptoms_set = set()

    with INPUT.open(newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            cell = row.get('Symptoms') or row.get('Symptom') or row.get('Symptoms ')
            if not cell:
                continue
            parts = split_symptoms(cell)
            for p in parts:
                # normalize and lower-case to deduplicate ignoring case
                symptoms_set.add(normalize(p).lower())

    symptoms = sorted(symptoms_set, key=lambda s: s.lower())

    # Write only the unique symptoms (lowercased) as requested
    with OUTPUT.open('w', newline='', encoding='utf-8') as out:
        writer = csv.writer(out)
        writer.writerow(["symptom"])
        for s in symptoms:
            writer.writerow([s])

    print(f"Wrote {OUTPUT} ({len(symptoms)} unique symptoms)")

if __name__ == '__main__':
    main()
