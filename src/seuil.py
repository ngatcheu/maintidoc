"""Expérience : un seuil sur le meilleur score de recherche détecte-t-il les questions hors sujet ?

Si le meilleur morceau trouvé est trop peu similaire à la question, on pourrait répondre
« pas dans la documentation » sans appeler le LLM : plus rapide, et sans risque d'invention.

Usage : python src/seuil.py
Résultat : eval/runs/<empreinte>/seuil.json
"""
import json

from config import CONFIG, RACINE, dossier_run, identite
from index import verifier_index
from search import QUESTIONS, chercher

HORS_SUJET = RACINE / CONFIG["evaluation"]["questions_hors_sujet"]


def meilleurs_scores() -> list[dict]:
    """Meilleur score de recherche de chaque question, dans le sujet ou non."""
    lignes = []
    for q in json.loads(QUESTIONS.read_text(encoding="utf-8")):
        dans_le_sujet = bool(q["pages"])
        lignes.append({"id": q["id"], "dans_le_sujet": dans_le_sujet, "question": q["question"]})
    for q in json.loads(HORS_SUJET.read_text(encoding="utf-8")):
        lignes.append({"id": q["id"], "dans_le_sujet": False, "question": q["question"]})
    for ligne in lignes:
        ligne["score"] = round(chercher(ligne["question"])[0].score, 3)
    return lignes


def erreurs(lignes: list[dict], seuil: float) -> tuple[list[int], list[int]]:
    """Questions rejetées à tort (dans le sujet, sous le seuil) et acceptées à tort."""
    rejetees = [l["id"] for l in lignes if l["dans_le_sujet"] and l["score"] < seuil]
    acceptees = [l["id"] for l in lignes if not l["dans_le_sujet"] and l["score"] >= seuil]
    return rejetees, acceptees


if __name__ == "__main__":
    verifier_index()
    lignes = meilleurs_scores()

    for l in sorted(lignes, key=lambda l: l["score"], reverse=True):
        etiquette = "SUJET     " if l["dans_le_sujet"] else "HORS SUJET"
        print(f"{l['score']:.3f}  {etiquette}  Q{l['id']:<4} {l['question'][:70]}")

    # Seuils candidats : à mi-chemin entre deux scores consécutifs
    scores = sorted({l["score"] for l in lignes})
    candidats = [round((a + b) / 2, 3) for a, b in zip(scores, scores[1:])]
    tableau = []
    for seuil in candidats:
        rejetees, acceptees = erreurs(lignes, seuil)
        tableau.append({"seuil": seuil, "rejetees_a_tort": rejetees, "acceptees_a_tort": acceptees})

    # Rejeter une vraie question coûte plus cher que laisser passer une question hors sujet :
    # le prompt sait encore dire « pas dans la documentation ». On minimise donc d'abord
    # les rejets à tort, puis les acceptations à tort.
    meilleur = min(tableau, key=lambda t: (len(t["rejetees_a_tort"]), len(t["acceptees_a_tort"]), -t["seuil"]))

    sujet = [l["score"] for l in lignes if l["dans_le_sujet"]]
    hors = [l["score"] for l in lignes if not l["dans_le_sujet"]]
    print(f"\nDans le sujet : {len(sujet)} questions, score min {min(sujet):.3f}")
    print(f"Hors sujet    : {len(hors)} questions, score max {max(hors):.3f}")
    print(f"Séparation parfaite possible : {'oui' if min(sujet) > max(hors) else 'non'}")
    print(f"\nMeilleur seuil : {meilleur['seuil']}")
    print(f"  rejetées à tort  : {meilleur['rejetees_a_tort'] or 'aucune'}")
    print(f"  acceptées à tort : {meilleur['acceptees_a_tort'] or 'aucune'}")

    sortie = dossier_run() / "seuil.json"
    rapport = {"run": identite(), "questions": lignes, "meilleur": meilleur, "candidats": tableau}
    sortie.write_text(json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nRapport écrit dans {sortie.relative_to(RACINE)}")
