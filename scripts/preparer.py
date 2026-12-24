#!/usr/bin/env python3
"""Assemble, dans publication/, les dossiers à envoyer à Hugging Face et à Kaggle.

Les CSV sont copiés à l'octet près depuis donnees/. Les fiches sont construites à partir de diffusion/jeux.json.
Seuls les fichiers déclarés dans ce JSON sont diffusés. Aucun accès réseau, aucune dépendance.
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SORTIE = RACINE / "publication"
SITE = "https://tunirisque.com"
DEPOT = "https://github.com/tunirisque/donnees-assurance-tunisie"
SLUG = "donnees-assurance-tunisie"
AVERTISSEMENT = (
    "TuniRisque est un média indépendant d'information et d'outils métier. Ce n'est pas un intermédiaire d'assurance : "
    "il ne présente, ne tarifie ni ne conclut aucun contrat."
)
ENTETE_HF = """---
license: cc-by-4.0
language:
- fr
- ar
pretty_name: "{titre}"
size_categories:
- 1K<n<10K
tags:
- insurance
- finance
- tunisia
- open-data
configs:
{configs}
---
"""


def charger(racine: Path = RACINE) -> dict:
    """Lit la description des jeux et vérifie que chaque CSV a exactement les colonnes décrites."""
    desc = json.loads((racine / "diffusion/jeux.json").read_text(encoding="utf-8"))
    for jeu in desc["jeux"]:
        chemin = racine / "donnees" / jeu["fichier"]
        with chemin.open(encoding="utf-8-sig", newline="") as f:
            lignes = csv.reader(f)
            entete = next(lignes)
            jeu["lignes"] = sum(1 for _ in lignes)
        attendu = [c["nom"] for c in jeu["colonnes"]]
        if entete != attendu:
            raise SystemExit(f"{jeu['fichier']} : colonnes {entete}, dictionnaire {attendu}. Mettre à jour diffusion/jeux.json.")
        if not jeu["lignes"]:
            raise SystemExit(f"{jeu['fichier']} : aucune ligne.")
    return desc


def corps(desc: dict, dossier: str, dictionnaire: bool) -> str:
    """Texte commun aux deux fiches. Le dictionnaire est omis pour Kaggle, qui l'affiche colonne par colonne."""
    t = [
        f"Jeux de données ouverts publiés par [TuniRisque]({SITE}/), un média indépendant consacré à l'assurance des entreprises en "
        "Tunisie. Chaque valeur provient d'une source primaire (rapports annuels de la FTUSA, portail des marchés publics) et renvoie "
        "à la page ou à la fiche d'origine.",
        f"> {AVERTISSEMENT}",
        f"**La version de référence est celle du site.** Cette copie est mise à jour depuis le [dépôt GitHub]({DEPOT}), qui recopie chaque "
        f"semaine les fichiers du site sans les modifier. Méthode et contrôles : [Méthodologie & sources]({SITE}/methodologie-sources/). "
        f"Corrections : [journal des modifications]({SITE}/journal/).",
        "## Contenu",
        "| Fichier | Contenu | Source primaire | Page du site |\n|---|---|---|---|\n"
        + "\n".join(f"| `{dossier}{j['fichier']}` | {j['contenu']} | {j['source']} | [Voir]({j['page']}) |" for j in desc["jeux"]),
        "Encodage UTF-8 avec BOM, séparateur virgule, point décimal. L'ordre des lignes n'exprime aucun classement. Une part de marché ou "
        "un montant est une donnée publiée, pas une appréciation de la société.",
        "## Limites" if not dictionnaire else "## Colonnes et limites",
    ]
    for j in desc["jeux"]:
        t.append(f"### {j['titre']} (`{j['fichier']}`)")
        if dictionnaire:
            t.append("| Colonne | Description |\n|---|---|\n" + "\n".join(f"| `{c['nom']}` | {c['description']} |" for c in j["colonnes"]))
        t.append("\n".join(f"- {x}" for x in j["limites"]))
    t.append("Les montants sont en monnaie courante, sans correction de l'inflation.")
    mentions: dict[str, list[str]] = {}
    for j in desc["jeux"]:
        mentions.setdefault(j["mention"], []).append(f"`{j['fichier']}`")
    t += [
        "## Licence et citation",
        "[Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.fr) : réutilisation "
        "libre, y compris commerciale, en citant la source primaire et TuniRisque, avec un lien vers la page d'origine et l'indication des "
        "modifications éventuelles. La licence couvre le travail de TuniRisque ; les documents sources restent soumis aux droits de leurs "
        "producteurs.",
        "\n".join(f"- {', '.join(f)} : « {m} »" for m, f in mentions.items()),
        "Référence complète :",
        f"```text\nTuniRisque, « {desc['titre']} », {SITE}/methodologie-sources/, CC BY 4.0.\n```",
        f"Une erreur ? Ouvrez une *issue* sur le [dépôt GitHub]({DEPOT}/issues) avec le fichier, la ligne et la source qui la contredit.",
    ]
    return "\n\n".join(t) + "\n"


def empreinte(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


def preparer(racine: Path = RACINE, sortie: Path = SORTIE, kaggle_id: str = f"tunirisque/{SLUG}") -> dict:
    desc = charger(racine)
    for nom in ("huggingface", "kaggle"):
        shutil.rmtree(sortie / nom, ignore_errors=True)
    hf, kg = sortie / "huggingface", sortie / "kaggle"
    (hf / "donnees").mkdir(parents=True)
    kg.mkdir(parents=True)

    for j in desc["jeux"]:
        shutil.copyfile(racine / "donnees" / j["fichier"], hf / "donnees" / j["fichier"])
        shutil.copyfile(racine / "donnees" / j["fichier"], kg / j["fichier"])
    shutil.copytree(racine / "graphiques", hf / "graphiques")
    shutil.copyfile(racine / "LICENSE.md", hf / "LICENSE.md")
    configs = "\n".join(
        f"- config_name: {j['config']}\n  data_files: donnees/{j['fichier']}" + ("\n  default: true" if i == 0 else "")
        for i, j in enumerate(desc["jeux"])
    )
    (hf / "README.md").write_text(
        ENTETE_HF.format(titre=desc["titre"], configs=configs) + f"\n# {desc['titre']}\n\n" + corps(desc, "donnees/", True), encoding="utf-8"
    )

    meta = {
        "id": kaggle_id,
        "title": desc["titre"],
        "subtitle": "Primes, sinistres, ratios et marchés publics d'assurance (FTUSA, HAICOP)",
        "description": corps(desc, "", False),
        "licenses": [{"name": "CC-BY-4.0"}],
        "keywords": ["insurance", "finance", "africa"],
        "resources": [
            {
                "path": j["fichier"],
                "description": f"{j['contenu']} Source : {j['source']}.",
                "schema": {"fields": [{"name": c["nom"], "description": c["description"], "type": c["type"]} for c in j["colonnes"]]},
            }
            for j in desc["jeux"]
        ],
    }
    texte = json.dumps(meta, ensure_ascii=False, indent=2) + "\n"
    (kg / "dataset-metadata.json").write_text(texte, encoding="utf-8")
    # Publié avec les données : permet de savoir si la version en ligne est déjà à jour, sans rien stocker ailleurs.
    empreintes = {p.name: empreinte(p) for p in sorted(kg.iterdir())}
    (kg / "empreintes.json").write_text(json.dumps(empreintes, indent=2) + "\n", encoding="utf-8")
    return desc


if __name__ == "__main__":
    for jeu in preparer()["jeux"]:
        print(f"{jeu['fichier']} : {jeu['lignes']} lignes")
    print(f"Dossiers prêts dans {SORTIE}")
