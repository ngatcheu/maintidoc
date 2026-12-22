"""Compare une expérience à la référence, question par question, et signale les régressions.

Une moyenne stable peut cacher une question perdue et une autre gagnée : la comparaison
se fait donc d'abord question par question, puis sur la moyenne.

Usage : python src/comparer.py              l'expérience courante (config.toml)
        python src/comparer.py <dossier>    un dossier de eval/runs, par exemple c4a5749f-essai
Code de sortie : 0 sans régression, 1 en cas de régression, 2 si rien n'est comparable.
Résultat : comparaison.json dans le dossier de l'expérience comparée.
"""
import json
import sys
import tomllib
from pathlib import Path

from config import RACINE, dossier_run

RUNS = RACINE / "eval" / "runs"
REFERENCE = tomllib.loads((RACINE / "eval" / "reference.toml").read_text(encoding="utf-8"))["empreinte"]


def lire(dossier: Path, fichier: str) -> dict | None:
    chemin = dossier / fichier
    return json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else None


def comparer_recherche(ref: dict, exp: dict) -> list[str]:
    """Régressions de rappel, par question puis en moyenne."""
    regressions = []
    rappels_ref = {q["id"]: q["rappel"] for q in ref["questions"] if q["rappel"] is not None}
    rappels_exp = {q["id"]: q["rappel"] for q in exp["questions"] if q["rappel"] is not None}

    print("Recherche (rappel par question)")
    for qid in sorted(rappels_ref.keys() | rappels_exp.keys()):
        avant, apres = rappels_ref.get(qid), rappels_exp.get(qid)
        if avant is None or apres is None:
            print(f"  Q{qid:<3} {'nouvelle' if avant is None else 'disparue'}, non comparée")
            continue
        if apres < avant:
            regressions.append(f"rappel Q{qid} : {avant:.0%} -> {apres:.0%}")
            marque = "RÉGRESSION"
        elif apres > avant:
            marque = "amélioration"
        else:
            marque = ""
        print(f"  Q{qid:<3} {avant:>4.0%} -> {apres:>4.0%}  {marque}")

    avant, apres = ref["rappel_moyen"], exp["rappel_moyen"]
    print(f"  Moyenne {avant:.0%} -> {apres:.0%}")
    if apres < avant:
        regressions.append(f"rappel moyen : {avant:.0%} -> {apres:.0%}")
    return regressions


def notes_par_modele(resultats: dict) -> dict[str, dict[int, float]]:
    notes: dict[str, dict[int, float]] = {}
    for r in resultats["resultats"]:
        if r["note"] is not None:
            notes.setdefault(r["modele"], {})[r["id"]] = r["note"]
    return notes


def comparer_generation(ref: dict, exp: dict) -> list[str]:
    """Régressions de notes de génération, par modèle et par question."""
    regressions = []
    notes_ref, notes_exp = notes_par_modele(ref), notes_par_modele(exp)
    print("Génération (notes par modèle)")
    for modele in sorted(notes_ref.keys() & notes_exp.keys()):
        communes = sorted(notes_ref[modele].keys() & notes_exp[modele].keys())
        if not communes:
            continue
        for qid in communes:
            avant, apres = notes_ref[modele][qid], notes_exp[modele][qid]
            if apres < avant:
                regressions.append(f"{modele} Q{qid} : note {avant} -> {apres}")
        moy_avant = sum(notes_ref[modele][q] for q in communes) / len(communes)
        moy_apres = sum(notes_exp[modele][q] for q in communes) / len(communes)
        print(f"  {modele} : {moy_avant:.0%} -> {moy_apres:.0%} sur {len(communes)} questions notées")
        if moy_apres < moy_avant:
            regressions.append(f"{modele} moyenne : {moy_avant:.0%} -> {moy_apres:.0%}")
    return regressions


if __name__ == "__main__":
    dossier_exp = RUNS / sys.argv[1] if len(sys.argv) > 1 else dossier_run()
    dossier_ref = RUNS / REFERENCE
    print(f"Référence  : {dossier_ref.name}")
    print(f"Expérience : {dossier_exp.name}\n")

    regressions = []
    compare = False
    for fichier, comparer in (("recherche.json", comparer_recherche), ("resultats.json", comparer_generation)):
        ref, exp = lire(dossier_ref, fichier), lire(dossier_exp, fichier)
        if ref and exp:
            regressions += comparer(ref, exp)
            compare = True
            print()

    if not compare:
        print("Rien à comparer : ni recherche.json ni resultats.json dans les deux dossiers.")
        sys.exit(2)

    verdict = "RÉGRESSION" if regressions else "OK"
    print(f"Verdict : {verdict}")
    for r in regressions:
        print(f"  - {r}")

    rapport = {"reference": REFERENCE, "experience": dossier_exp.name, "verdict": verdict, "regressions": regressions}
    (dossier_exp / "comparaison.json").write_text(
        json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    sys.exit(1 if regressions else 0)
