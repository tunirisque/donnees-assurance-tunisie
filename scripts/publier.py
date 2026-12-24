#!/usr/bin/env python3
"""Envoie les jeux de données à Hugging Face ou à Kaggle : python scripts/publier.py hf|kaggle [--a-blanc]

- Sans les secrets nécessaires, le script l'indique et s'arrête sans erreur.
- --a-blanc prépare et contrôle les fichiers, sans aucun appel réseau, même si les secrets sont présents.
- Hugging Face : le dépôt doit déjà exister (le jeton limité à ce dépôt ne permet pas de le créer).
- Kaggle : le premier envoi crée le jeu en privé. Le script ne rend jamais un jeu public : cela se fait à la main, sur le site.
  Ne pas utiliser « kaggle datasets metadata --update » : sans « isPrivate » dans le fichier, cette commande rend le jeu public.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preparer import SLUG, SORTIE, preparer  # noqa: E402

HF_DEPOT = f"tunirisque/{SLUG}"


def secret(nom: str) -> str:
    return (os.environ.get(nom) or "").strip()


def note(message: str) -> None:
    print(f"::notice::{message}" if os.environ.get("GITHUB_ACTIONS") else message)


def inventaire(dossier: Path) -> None:
    for p in sorted(x for x in dossier.rglob("*") if x.is_file()):
        print(f"  {p.relative_to(dossier)} ({p.stat().st_size} octets)")


def publier_hf(a_blanc: bool) -> int:
    jeton = secret("HF_TOKEN")
    if not a_blanc and not jeton:
        note("Hugging Face : HF_TOKEN absent, rien n'est envoyé.")
        return 0
    preparer()
    dossier = SORTIE / "huggingface"
    if a_blanc:
        print(f"À blanc : seraient envoyés à Hugging Face ({HF_DEPOT}) :")
        inventaire(dossier)
        return 0

    from huggingface_hub import HfApi
    from huggingface_hub.errors import RepositoryNotFoundError

    api = HfApi(token=jeton)
    try:
        # Un fichier identique n'est pas renvoyé ; si rien n'a changé, la bibliothèque ne crée pas de commit.
        info = api.upload_folder(
            repo_id=HF_DEPOT,
            repo_type="dataset",
            folder_path=dossier,
            delete_patterns=["donnees/*", "graphiques/*"],
            commit_message="Mise à jour depuis tunirisque.com",
        )
    except RepositoryNotFoundError:
        print(f"Hugging Face : le jeu {HF_DEPOT} n'existe pas ou le jeton n'y a pas accès en écriture.", file=sys.stderr)
        return 1
    print(f"Hugging Face : à jour, {info.commit_url}")
    return 0


def client_kaggle(cle: str):
    """Kaggle a deux sortes de clés : l'ancienne (KAGGLE_USERNAME + KAGGLE_KEY) et le jeton « KGAT_… » (KAGGLE_API_TOKEN)."""
    if cle.upper().startswith("KGAT_"):
        os.environ.pop("KAGGLE_KEY", None)
        os.environ["KAGGLE_API_TOKEN"] = cle
    else:
        os.environ["KAGGLE_KEY"] = cle
        os.environ["KAGGLE_USERNAME"] = secret("KAGGLE_USERNAME")
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    return api


def kaggle_existe(api, ref: str) -> bool:
    from requests.exceptions import HTTPError

    try:
        api.dataset_status(ref)
        return True
    except HTTPError as e:
        # Kaggle peut répondre 403 pour un jeu qui n'existe pas ; en cas de vrai refus, la création échoue ensuite.
        if e.response is not None and e.response.status_code in (403, 404):
            return False
        raise


def kaggle_a_jour(api, ref: str, dossier: Path) -> bool:
    """Compare les empreintes en ligne aux empreintes locales. En cas de doute, répond non : une version de trop est sans danger."""
    from requests.exceptions import HTTPError

    with tempfile.TemporaryDirectory() as tmp:
        try:
            api.dataset_download_file(ref, "empreintes.json", path=tmp, force=True, quiet=True, unzip=True)
            en_ligne = json.loads((Path(tmp) / "empreintes.json").read_text(encoding="utf-8"))
        except (HTTPError, OSError, ValueError):
            return False
    return en_ligne == json.loads((dossier / "empreintes.json").read_text(encoding="utf-8"))


def publier_kaggle(a_blanc: bool) -> int:
    utilisateur, cle = secret("KAGGLE_USERNAME"), secret("KAGGLE_KEY")
    if not a_blanc and not (utilisateur and cle):
        note("Kaggle : KAGGLE_USERNAME ou KAGGLE_KEY absent, rien n'est envoyé.")
        return 0
    ref = f"{(utilisateur or 'tunirisque').lower()}/{SLUG}"
    preparer(kaggle_id=ref)
    dossier = SORTIE / "kaggle"
    if a_blanc:
        print(f"À blanc : seraient envoyés à Kaggle ({ref}) :")
        inventaire(dossier)
        return 0

    api = client_kaggle(cle)
    if not kaggle_existe(api, ref):
        rep = api.dataset_create_new(str(dossier), public=False, quiet=True)
        action = "jeu créé en privé"
    elif kaggle_a_jour(api, ref, dossier):
        print("Kaggle : déjà à jour, aucune nouvelle version.")
        return 0
    else:
        rep = api.dataset_create_version(str(dossier), "Mise à jour depuis tunirisque.com", quiet=True)
        action = "nouvelle version envoyée"
    if getattr(rep, "error", None):
        print(f"Kaggle : échec, {rep.error}", file=sys.stderr)
        return 1
    print(f"Kaggle : {action}, https://www.kaggle.com/datasets/{ref}")
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cible", choices=["hf", "kaggle"])
    p.add_argument("--a-blanc", action="store_true")
    a = p.parse_args()
    sys.exit((publier_hf if a.cible == "hf" else publier_kaggle)(a.a_blanc))
