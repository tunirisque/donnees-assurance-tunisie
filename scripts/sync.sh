#!/usr/bin/env bash
# Recopie les fichiers publiés sur tunirisque.com, sans les modifier.
# Le site est la version de référence, relue avant publication : ce dépôt n'en est que le miroir.
set -euo pipefail

BASE="https://tunirisque.com/donnees"
FICHIERS=(
  "marche_tunisie.csv"
  "branches_hors_sante.csv"
  "marches_publics_assurance.csv"
  "societes_historique.csv"
)
GRAPHIQUES=(incendie risques-divers transport)

cd "$(dirname "$0")/.."
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

get() { # get <url> <destination> : n'écrase la destination que si le téléchargement a réussi
  curl -fsSL --retry 3 --max-time 60 -A "tunirisque-donnees-sync" "$1" -o "$tmp/f"
  [ -s "$tmp/f" ] || { echo "Fichier vide : $1" >&2; exit 1; }
  mv "$tmp/f" "$2"
}

for f in "${FICHIERS[@]}"; do
  get "$BASE/$f" "donnees/$f"
  head -c 3 "donnees/$f" | grep -q $'\xef\xbb\xbf' || { echo "BOM UTF-8 absent : $f (réponse inattendue ?)" >&2; exit 1; }
done
for g in "${GRAPHIQUES[@]}"; do
  get "$BASE/graphiques/$g.svg" "graphiques/$g.svg"
  grep -q '<svg' "graphiques/$g.svg" || { echo "SVG invalide : $g" >&2; exit 1; }
done
echo "Synchronisation terminée."
