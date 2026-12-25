"""Contrôles sans réseau : fiches, fichiers diffusés et décisions du script de publication."""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "scripts"))
import preparer  # noqa: E402
import publier  # noqa: E402

SECRETS = ("HF_TOKEN", "KAGGLE_USERNAME", "KAGGLE_KEY", "KAGGLE_API_TOKEN")
FICHIERS = {"marche_tunisie.csv", "branches_hors_sante.csv", "marches_publics_assurance.csv", "societes_historique.csv"}


def erreur_http(code: int):
    from requests.exceptions import HTTPError

    return HTTPError(response=SimpleNamespace(status_code=code))


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        propre = {k: v for k, v in os.environ.items() if k not in SECRETS}
        coupe = mock.Mock(side_effect=AssertionError("appel réseau"))
        for p in (
            mock.patch.dict(os.environ, propre, clear=True),
            mock.patch.object(socket.socket, "connect", coupe),
            mock.patch.object(publier, "SORTIE", self.tmp),
            mock.patch.object(publier, "preparer", lambda **k: preparer.preparer(sortie=self.tmp, **k)),
        ):
            p.start()
            self.addCleanup(p.stop)


class Fiches(Base):
    def setUp(self):
        super().setUp()
        preparer.preparer(sortie=self.tmp)
        self.hf = (self.tmp / "huggingface/README.md").read_text(encoding="utf-8")
        self.kaggle = json.loads((self.tmp / "kaggle/dataset-metadata.json").read_text(encoding="utf-8"))

    def test_csv_identiques_et_seuls_prevus(self):
        for dossier in ("huggingface/donnees", "kaggle"):
            csvs = {p.name for p in (self.tmp / dossier).glob("*.csv")}
            self.assertEqual(csvs, FICHIERS)  # le registre des courtiers n'est jamais diffusé (D-104)
            for f in FICHIERS:
                self.assertEqual((self.tmp / dossier / f).read_bytes(), (RACINE / "donnees" / f).read_bytes())

    def test_licence(self):
        self.assertIn("\nlicense: cc-by-4.0\n", self.hf)
        self.assertEqual(self.kaggle["licenses"], [{"name": "CC-BY-4.0"}])
        self.assertIn("license: CC-BY-4.0\n", (RACINE / "CITATION.cff").read_text(encoding="utf-8"))
        for texte in (self.hf, self.kaggle["description"], (RACINE / "README.md").read_text(encoding="utf-8")):
            self.assertIn("(CC BY 4.0)", texte)
            self.assertNotRegex(texte, r"(?i)by-nc")

    def test_colonnes_decrites_dans_les_deux_fiches(self):
        for j in preparer.charger()["jeux"]:
            for c in j["colonnes"]:
                for texte in (self.hf, self.kaggle["description"]):
                    self.assertIn(f"| `{c['nom']}` | {c['description']} |", texte)

    def test_aucune_adresse_electronique(self):
        for p in self.tmp.rglob("*"):
            if p.is_file():
                self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.\w", p.read_text(encoding="utf-8-sig")), p.name)

    def test_limites_de_kaggle(self):
        self.assertTrue(6 <= len(self.kaggle["title"]) <= 50)
        self.assertTrue(20 <= len(self.kaggle["subtitle"]) <= 80)
        self.assertTrue(6 <= len(self.kaggle["id"].split("/")[1]) <= 50)

    def test_colonne_inconnue_refusee(self):
        racine = self.tmp / "racine"
        for d in ("donnees", "diffusion"):
            shutil.copytree(RACINE / d, racine / d)
        f = racine / "donnees/marche_tunisie.csv"
        f.write_text(f.read_text(encoding="utf-8").replace("texte_source", "autre", 1), encoding="utf-8")
        with self.assertRaises(SystemExit):
            preparer.charger(racine)


class Decisions(Base):
    def test_sans_secret_rien_n_est_prepare(self):
        self.assertEqual((publier.publier_hf(False), publier.publier_kaggle(False)), (0, 0))
        os.environ["KAGGLE_USERNAME"] = "tunirisque"  # secret incomplet
        self.assertEqual(publier.publier_kaggle(False), 0)
        self.assertEqual(list(self.tmp.iterdir()), [])

    def test_a_blanc_sans_reseau_meme_avec_secrets(self):
        os.environ.update(HF_TOKEN="x", KAGGLE_USERNAME="tunirisque", KAGGLE_KEY="x")
        with mock.patch.object(publier, "client_kaggle", side_effect=AssertionError):
            self.assertEqual((publier.publier_hf(True), publier.publier_kaggle(True)), (0, 0))

    def kaggle(self, api) -> int:
        os.environ.update(KAGGLE_USERNAME="tunirisque", KAGGLE_KEY="x")
        with mock.patch.object(publier, "client_kaggle", return_value=api):
            return publier.publier_kaggle(False)

    def test_kaggle_premier_envoi_prive(self):
        for code in (403, 404):
            api = mock.Mock()
            api.dataset_status.side_effect = erreur_http(code)
            api.dataset_create_new.return_value = SimpleNamespace(error=None)
            self.assertEqual(self.kaggle(api), 0)
            self.assertIs(api.dataset_create_new.call_args.kwargs["public"], False)
            api.dataset_create_version.assert_not_called()

    def test_kaggle_a_jour_ou_modifie(self):
        for en_ligne, versions in ((None, 0), ("{}", 1), ("illisible", 1)):
            api = mock.Mock()
            api.dataset_create_version.return_value = SimpleNamespace(error="")

            def telecharger(ref, nom, path, contenu=en_ligne, **_):
                attendu = (self.tmp / "kaggle/empreintes.json").read_text(encoding="utf-8")
                (Path(path) / nom).write_text(attendu if contenu is None else contenu, encoding="utf-8")

            api.dataset_download_file.side_effect = telecharger
            self.assertEqual(self.kaggle(api), 0)
            self.assertEqual(api.dataset_create_version.call_count, versions)
            api.dataset_create_new.assert_not_called()
            api.dataset_metadata_update.assert_not_called()  # rendrait le jeu public

    def test_kaggle_erreur_signalee(self):
        api = mock.Mock()
        api.dataset_status.side_effect = erreur_http(404)
        api.dataset_create_new.return_value = SimpleNamespace(error="refus")
        self.assertEqual(self.kaggle(api), 1)
        api.dataset_status.side_effect = erreur_http(401)
        with self.assertRaises(Exception):
            self.kaggle(api)

    def test_kaggle_validations_de_la_vraie_bibliotheque(self):
        os.environ["KAGGLE_CONFIG_DIR"] = str(self.tmp / "config")
        os.environ["KAGGLE_USERNAME"] = "tunirisque"
        api = publier.client_kaggle("0" * 32)
        preparer.preparer(sortie=self.tmp)
        client, envoyes = mock.MagicMock(), []
        creer = client.__enter__.return_value.datasets.dataset_api_client.create_dataset
        creer.return_value = SimpleNamespace(error="")
        with (
            mock.patch.object(api, "dataset_status", side_effect=erreur_http(404)),
            mock.patch.object(api, "upload_files", side_effect=lambda req, *a, **k: envoyes.append(req)),
            mock.patch.object(api, "build_kaggle_client", return_value=client),
        ):
            api.dataset_create_new(str(self.tmp / "kaggle"), public=False, quiet=True)
        requete = creer.call_args.args[0]
        self.assertTrue(requete.is_private)
        self.assertEqual((requete.owner_slug, requete.license_name), ("tunirisque", "CC-BY-4.0"))

    def test_jeton_kaggle_nouveau_format(self):
        with redirect_stdout(io.StringIO()), mock.patch("kaggle.api.kaggle_api_extended.KaggleApi.authenticate"):
            os.environ.update(KAGGLE_USERNAME="tunirisque", KAGGLE_KEY="KGAT_x")
            publier.client_kaggle("KGAT_x")
        self.assertEqual(os.environ.get("KAGGLE_API_TOKEN"), "KGAT_x")
        self.assertNotIn("KAGGLE_KEY", os.environ)

    def test_hf_depot_absent(self):
        from huggingface_hub.errors import RepositoryNotFoundError

        os.environ["HF_TOKEN"] = "x"
        erreur = RepositoryNotFoundError("absent", response=mock.Mock())
        with mock.patch("huggingface_hub.HfApi.upload_folder", side_effect=erreur) as envoi:
            self.assertEqual(publier.publier_hf(False), 1)
        self.assertEqual(envoi.call_args.kwargs["repo_type"], "dataset")


if __name__ == "__main__":
    unittest.main()
