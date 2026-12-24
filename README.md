# Données ouvertes sur l'assurance en Tunisie (TuniRisque)

Ce dépôt est le miroir des jeux de données ouverts publiés par [TuniRisque](https://tunirisque.com/), un média indépendant consacré à l'assurance des entreprises en Tunisie. Chaque valeur provient d'une source primaire officielle : FTUSA, CGA ou portail des marchés publics. Elle est datée et renvoie à la page ou à la fiche d'origine.

> TuniRisque est un média indépendant d'information et d'outils métier. Ce n'est pas un intermédiaire d'assurance : il ne présente, ne tarifie ni ne conclut aucun contrat.

**La version de référence est celle du site.** Ce dépôt la recopie chaque semaine, sans la modifier (voir [Mise à jour](#mise-à-jour)). La méthode, les contrôles et les limites de chaque jeu sont détaillés sur la page [Méthodologie & sources](https://tunirisque.com/methodologie-sources/).

## Contenu

| Fichier | Contenu | Source primaire | Page du site |
|---|---|---|---|
| [`donnees/marche_tunisie.csv`](donnees/marche_tunisie.csv) | Primes émises, parts de marché, sinistres, ratios, frais et résultats : marché, branches et sociétés, sur les trois derniers exercices | Rapport annuel de la FTUSA | [L'assurance tunisienne en chiffres](https://tunirisque.com/assurance-tunisienne-en-chiffres/) |
| [`donnees/branches_hors_sante.csv`](donnees/branches_hors_sante.csv) | Incendie, risques techniques et divers, transport : totaux du marché depuis 2018 | Rapports annuels de la FTUSA, contrôlés par le rapport du CGA | [Branches hors santé](https://tunirisque.com/assurance-tunisienne-en-chiffres/#branches-hors-sante) |
| [`donnees/societes_historique.csv`](donnees/societes_historique.csv) | Primes émises et sinistres réglés par société et par branche, exercices 2017 à 2025 | Rapports annuels de la FTUSA, confrontés entre eux | [Observatoire, historique par société](https://tunirisque.com/observatoire-assureurs-tunisie/#historique) |
| [`donnees/marches_publics_assurance.csv`](donnees/marches_publics_assurance.csv) | Avis et résultats des appels d'offres publics dont l'objet porte sur l'assurance | Portail national des marchés publics (HAICOP) | [Marchés publics d'assurance](https://tunirisque.com/marches-publics-assurance/) |
| [`graphiques/`](graphiques/) | Primes émises et sinistres payés depuis 2018, par branche hors santé (SVG, données lisibles dans la balise `<desc>`) | Rapports annuels de la FTUSA | [Branches hors santé](https://tunirisque.com/assurance-tunisienne-en-chiffres/#branches-hors-sante) |

Tous les fichiers CSV sont encodés en UTF-8 avec BOM. Le séparateur est la virgule. Une valeur qui contient une virgule ou un guillemet est placée entre guillemets.

## Que contiennent les colonnes ?

### `marche_tunisie.csv`

Une ligne par observation : une série, pour une branche, une entité et un exercice.

| Colonne | Description |
|---|---|
| `serie` | Indicateur : primes_emises, part_de_marche, sinistres_regles, part_sinistres, charge_sinistres, primes_acquises, ratio_sp_hors_frais, ratio_sp_avec_frais, frais_gestion, provisions_techniques, variation_provisions_sinistres, etc. frais_gestion est un montant en MD ou, en %, la part des frais dans les primes acquises (dans les primes émises pour la branche vie). provisions_techniques est un stock en fin d’exercice (provision mathématique pour la branche vie) ; variation_provisions_sinistres est la variation, sur l’exercice, de la provision pour sinistres à payer. |
| `branche` | Branche d'assurance (`automobile`, `groupe_maladie`, `incendie`, `transport`, `vie`, `risques_divers`, `risques_agricoles`, `credit`…). `toutes` désigne l'ensemble des branches. |
| `entite_slug` | Identifiant de l'entité. `marche` désigne le total du marché ; les autres valeurs désignent une société d'assurance. |
| `entite_libelle` | Nom de l'entité, normalisé. |
| `annee` | Exercice comptable. |
| `valeur` | Valeur numérique, dans l'unité d'origine du rapport. |
| `unite` | `DT`, `MD` (millions de dinars), `dinars` ou `%`. Les unités d'origine sont conservées : vérifiez-les avant toute somme. |
| `page` | Page imprimée du rapport de la FTUSA où figure la valeur. |
| `texte_source` | Nombre tel qu'il est imprimé dans le rapport. |

L'ordre des lignes n'exprime aucun classement. Une part de marché est une donnée publiée par la FTUSA, pas une appréciation de la société.

### `branches_hors_sante.csv`

Une ligne par branche, série et exercice, pour le total du marché uniquement.

| Colonne | Description |
|---|---|
| `branche`, `branche_libelle` | Branche (`incendie`, `risques_divers`, `transport`) et son libellé. |
| `serie` | Indicateur (primes émises, part de la branche, sinistres réglés, charge de sinistres, primes acquises, rapports sinistres/primes, frais de gestion, résultat technique). |
| `annee` | Exercice comptable. |
| `valeur`, `unite` | Valeur et unité d'origine. |
| `rapport_exercice` | Édition du rapport de la FTUSA d'où provient la valeur : la plus récente qui couvre l'exercice. |
| `page`, `texte_source` | Page imprimée et nombre tel qu'il est imprimé. |
| `source_url` | Adresse du rapport de la FTUSA (PDF). |
| `nb_editions` | Nombre d'éditions du rapport qui publient cette valeur. |
| `revision` | `true` si la valeur a été révisée d'une édition à l'autre. |

Les montants sont en dinars courants, sans correction de l'inflation. La responsabilité civile n'est pas isolée par la FTUSA : elle est incluse dans « risques techniques et divers ».

### `societes_historique.csv`

Une ligne par société (ou total du marché), branche, série et exercice. Un même exercice figure dans un à trois rapports de la FTUSA : les montants imprimés ont été confrontés, et chaque valeur porte un statut.

| Colonne | Description |
|---|---|
| `societe` | Identifiant stable de la société, commun à tous les jeux ; « marche » pour la ligne TOTAL du tableau. |
| `societe_libelle` | Dénomination actuelle de la société. Un ancien nom (AMI, Salim, El Amana Takaful…) est rattaché à la même entité. |
| `branche` | toutes, automobile, groupe_maladie, transport, incendie, risques_divers, credit, risques_agricoles ou vie. |
| `branche_libelle` | Nom de la branche en toutes lettres. |
| `serie` | primes_emises ou sinistres_regles. |
| `annee` | Exercice auquel la valeur se rapporte. |
| `valeur` | Montant en dinars courants. Un montant négatif est imprimé comme tel par la FTUSA. |
| `unite` | DT (dinars tunisiens). |
| `statut` | `concordant` (au moins deux rapports, aucun désaccord), `tranche` (désaccord départagé par un recoupement), `revision_mineure` (écart inférieur à 0,1 %, montant le plus récent) ou `edition_unique` (dernier exercice, un seul rapport). |
| `reserve` | true si le montant est imprimé sans désaccord, mais qu’un taux de croissance, une somme de branches ou un total du même rapport ne se recalcule pas. |
| `nb_editions` | Nombre de rapports annuels qui impriment un montant pour cette ligne et cet exercice. |
| `nb_editions_concordantes` | Nombre de ces rapports qui impriment le montant retenu. |
| `rapport_exercice` | Exercice du rapport FTUSA cité pour la valeur. |
| `page` | Page de ce rapport où figure la valeur. |
| `texte_source` | Nombre tel qu’il est imprimé sur la page citée. |
| `source_url` | Adresse du rapport FTUSA (PDF). |

Limites :

- les montants que les rapports ne permettent pas de départager ne figurent pas dans le fichier ; ils sont listés [sur le site](https://tunirisque.com/observatoire-assureurs-tunisie/#historique) avec les montants imprimés ;
- la FTUSA ne publie pas les sinistres « toutes branches » par société ;
- diviser les sinistres réglés par les primes émises ne donne pas un ratio S/P : il y manque les provisions et les primes acquises ;
- les montants sont en dinars courants, sans correction de l'inflation.

L'ordre des lignes n'exprime aucun classement.

### `marches_publics_assurance.csv`

Une ligne par avis d'appel d'offres (`type = avis`) ou par résultat (`type = resultat`). Les données sont minimisées : ni pièces jointes, ni identifiant RNE, ni coordonnées.

| Colonne | Description |
|---|---|
| `type` | `avis` ou `resultat`. |
| `id` | Identifiant de l'avis ou du résultat sur le portail. |
| `avis_id` | Avis auquel se rattache la ligne. |
| `publie_le` | Date de publication sur le portail (AAAA-MM-JJ). |
| `acheteur` | Acheteur public. |
| `objet` | Objet de l'avis ou du lot, dans la langue du portail. |
| `date_limite` | Date limite de remise des offres (avis uniquement). |
| `etat_ou_categorie` | État de l'avis, ou catégorie du résultat. |
| `montant_ht_tnd`, `montant_ttc_tnd` | Montants attribués, en dinars (résultats uniquement, lorsqu'ils sont publiés). |
| `attributaire` | Titulaire du marché, lorsqu'il est identifié. |
| `url_source` | Fiche officielle sur marchespublics.gov.tn. |

Ce fichier ne permet pas de compter les marchés par compagnie : une attribution reflète l'offre retenue pour un cahier des charges donné, pas une appréciation de l'assureur.

## Licence et réutilisation

Les données et les graphiques sont diffusés sous licence [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/deed.fr) (voir [`LICENSE.md`](LICENSE.md)). Un média, un analyste ou une entreprise peut les reprendre gratuitement, y compris à des fins commerciales, en citant la source primaire et TuniRisque, avec un lien vers la page d'origine :

> Source : FTUSA, calculs TuniRisque (https://tunirisque.com)

Pour les marchés publics : « Source : Portail national de la commande publique (HAICOP), traitement TuniRisque ». Signalez toute modification apportée aux données. La licence couvre le travail de TuniRisque ; les documents sources restent soumis aux droits de leurs producteurs.

Pour citer le jeu de données dans un travail universitaire, utilisez le bouton « Cite this repository » (fichier [`CITATION.cff`](CITATION.cff)).

## Mise à jour

Une [tâche automatique](.github/workflows/sync.yml) recopie chaque mardi les fichiers publiés sur tunirisque.com et enregistre un commit lorsqu'ils ont changé. Elle ne modifie jamais une valeur : toute publication ou correction passe d'abord par le site, après relecture humaine. Les corrections sont listées dans le [journal des modifications](https://tunirisque.com/journal/).

La même tâche prépare les copies destinées à Hugging Face et à Kaggle ([`scripts/publier.py`](scripts/publier.py)) à partir de ces fichiers et des fiches décrites dans [`diffusion/jeux.json`](diffusion/jeux.json). Le registre des intermédiaires n'est pas diffusé ici : il se télécharge uniquement sur le site.

Vous avez repéré une erreur ? Ouvrez une *issue* en indiquant le fichier, la ligne et la source qui la contredit.
