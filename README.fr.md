# boamp-llm-eval

English: [README.md](README.md)

Article sur LinkedIn : [Trois modèles Claude face à 500 avis du BOAMP](https://www.linkedin.com/pulse/trois-mod%C3%A8les-claude-face-%C3%A0-500-avis-du-boamp-un-petit-bringold-eaule/). Version anglaise : [Three Claude models, 500 French public tenders](https://www.linkedin.com/pulse/three-claude-models-500-french-public-tenders-small-edge-bringold-r6zwe/).

Un petit banc d'essai reproductible. Trois modèles Claude extraient des champs structurés d'avis de marchés publics français (BOAMP), et chaque champ est noté face à une référence. Tout est dans le dépôt : les 100 avis, les réponses brutes des modèles, le code de notation et le suivi des coûts.

Les modèles sont Claude Haiku 5.5, Sonnet 5.5 et Opus 5.5. Les neuf champs : acheteur, objet, lieu d'exécution, procédure, date limite, codes CPV, lots, montant estimé et critères d'attribution.

Lisez les limites avant les chiffres. Sur les deux premières séries, l'entrée n'est pas l'avis publié, et les intervalles de confiance se recouvrent. Sur la première série, les données n'établissent aucun classement ; sur la seconde (500 avis), seul l'écart d'Opus sur Haiku est établi, et il est petit. La troisième série lit les pages publiées : Opus n'y fait pas mieux que Haiku.

## Ce que fait l'outil

1. `build` tire 100 avis dans les données ouvertes du BOAMP (du 1er septembre au 15 novembre 2026) et les répartit en 80 pour la mise au point et 20 pour un hold-out. L'échantillon est stratifié par famille (JOUE 40, FNS 35, MAPA 25) et par type de marché.
2. Chaque avis est rendu en texte français, les données personnelles sont masquées, et les champs structurés servent de référence.
3. Un seul prompt figé et un seul schéma JSON partent vers les trois modèles par l'API Message Batches.
4. Chaque champ a sa métrique (égalité normalisée, F1 sur des ensembles, tolérance sur les montants et les dates). Un bootstrap donne des intervalles à 95 %.
5. Le rapport donne les scores, les intervalles, le coût par avis et le nombre de réponses inexploitables.

## Relancer

Il faut Python 3.13 ou plus récent et [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run ruff check .
```

Refaire le rapport à partir des réponses enregistrées. Aucun réseau, aucune clé d'API.

```bash
uv run python -m boamp_eval.report_md      # écrit reports/results-2026-11.md
uv run python -m boamp_eval.errors         # écrit reports/analyse-erreurs.md
uv run python -m boamp_eval.batch replay --model claude-opus-5-5 --split dev --name e3-dev-opus
```

Relancer les modèles. Cela coûte de l'argent. La clé ne passe que par l'environnement de la commande.

```bash
export ANTHROPIC_API_KEY=...   # votre propre clé
uv run python -m boamp_eval.batch estimate --model claude-sonnet-5-5 --split dev --name mon-essai
uv run python -m boamp_eval.batch submit   --model claude-sonnet-5-5 --split dev --name mon-essai
uv run python -m boamp_eval.batch collect  --model claude-sonnet-5-5 --split dev --name mon-essai
```

`estimate` chiffre le pire cas. `submit` refuse de partir si le registre `data/costs-ledger.json` dépasserait le plafond fixé dans `src/boamp_eval/costs.py` (15 $ par défaut). `--effort` règle le niveau d'effort (défaut de l'outil : `low`). `--split holdout` est refusé tant que `docs/FREEZE.md` n'est pas versionné.

Reconstruire le jeu depuis l'API du BOAMP (réseau nécessaire) :

```bash
uv run python -m boamp_eval.build --seed 20261118 --out data
```

La base du BOAMP évolue : une reconstruction peut différer des fichiers versionnés. Ce sont ces derniers qui font référence.

## Quatrième série : avis initial et rectificatif (v4)

Tâche choisie parce qu'elle demande de croiser plusieurs documents : le modèle lit un avis initial du JOUE et le rectificatif qui le modifie, puis rend l'état final (date limite, objet, lots avec titre, valeur et critères) et la liste des modifications (champs modifiés, lots ajoutés, supprimés ou modifiés). Protocole gelé avant tout appel (`docs/FREEZE-v4.md`, avec deux avenants commités avant les appels de test). 60 paires tirées au hasard (graine `boamp-v4-20261130`) parmi les rectificatifs du 1er septembre au 29 novembre 2026, 30 où seule la date limite change et 30 avec au moins un autre changement. La référence vient des données structurées des deux fichiers XML de la DILA. Haiku 5.5, Sonnet 5.5 et Opus 5.5, effort `low`, un passage (puis un 2e passage de contrôle, voir plus bas), tarif lot. Rapport : `reports/results-v4.md` ; analyse : `uv run python reports/analyse_v4.py`.

| Modèle | `v4_global`, 60 paires [IC 95 %] | État final | Modifications | Coût par paire (USD) |
|---|---|---|---|---|
| Haiku 5.5 | 0,873 [0,828 ; 0,914] | 0,895 | 0,850 | 0,00067 |
| Sonnet 5.5 | 0,920 [0,882 ; 0,953] | 0,920 | 0,921 | 0,01300 |
| Opus 5.5 | 0,899 [0,852 ; 0,940] | 0,917 | 0,881 | 0,02644 |

Écarts appariés, IC à 98,33 % (Bonferroni sur 3 comparaisons) : Sonnet moins Haiku +0,048 [+0,015 ; +0,085], établi. Opus moins Haiku +0,026 [-0,018 ; +0,070] et Opus moins Sonnet -0,021 [-0,057 ; +0,006] : non établis. Le plus gros modèle ne fait pas mieux que le modèle intermédiaire sur cette tâche. Coût total de la série : 2,5306 USD (9,1829 USD pour le projet, registre `data/costs-ledger.json`). Limites : un rectificatif publié au JOUE est un avis complet, donc l'état final se lit dans le rectificatif seul ; seule la liste des modifications demande les deux documents. 94 % des changements réels sont des reports de date limite, d'où l'échantillon stratifié : le score global ne reflète pas la répartition réelle. Les ajouts et suppressions de lots sont presque absents des données (4 paires au comptage de faisabilité). Les trois modèles ont inventé une date limite finale sur les 3 paires où la référence n'en a pas. Les changements en texte libre ou dans les documents de consultation ne sont pas dans la référence.

Passage de contrôle (2e passage, mêmes 60 paires, même consigne, même schéma, même notation, avenant 3 du gel commité avant les appels ; rapport `reports/results-v4-pass2.md`) : `v4_global` Haiku 0,877, Sonnet 0,916, Opus 0,910. Sonnet moins Haiku tient : +0,039, IC à 98,33 % [+0,002 ; +0,077] (1er passage +0,048). Opus moins Sonnet n'est de nouveau pas établi sur `v4_global` (-0,006, IC [-0,021 ; +0,005]). Moyenne des deux passages par paire : Haiku 0,875, Sonnet 0,918, Opus 0,904 ; Sonnet moins Haiku +0,043 [+0,013 ; +0,077]. D'un passage à l'autre, le score d'une paire a changé pour 13 paires sur 60 avec Haiku, 3 avec Sonnet et 3 avec Opus. Coût du 2e passage : 2,4148 USD (11,5978 USD pour le projet). La borne basse de l'IC du 2e passage est proche de 0, et les deux passages portent sur les mêmes 60 paires : ils mesurent la variabilité des réponses des modèles, pas un nouvel échantillon d'avis. Dans cette copie, les dates des commits sont celles de la publication ; le gel et ses trois avenants précèdent les appels dans le dépôt d'origine.

## Troisième série : 60 avis, page publiée (v3)

Une tâche plus dure, choisie pour donner une chance à Opus, avec un protocole gelé avant le moindre appel sur le jeu de test (`docs/FREEZE-v3.md` : jeu, consigne, notation, règle de décision et empreintes SHA-256 de chaque fichier). Cette fois le modèle lit la page publiée de l'avis, tirée du dump XML de la DILA, et extrait chaque lot : titre, valeur et critères d'attribution. La référence vient des données structurées du même fichier. 60 avis JOUE parus à partir du 25 novembre 2026, tirés au hasard, aucun commun avec les séries précédentes. Haiku 5.5 et Opus 5.5, effort `low`, un seul passage, tarif lot. Rapport : `reports/results-v3.md` ; analyse : `uv run python reports/analyse_v3.py`.

| Modèle | `v3_global`, 60 avis [IC 95 %] | Coût par avis (USD) |
|---|---|---|
| Haiku 5.5 | 0,853 [0,795 ; 0,906] | 0,00075 |
| Opus 5.5 | 0,857 [0,799 ; 0,910] | 0,02986 |

Opus moins Haiku : +0,004, IC 95 % apparié [-0,019 ; +0,027]. L'intervalle contient 0 : pas de différence démontrée, pour un coût par avis environ 40 fois plus élevé. Limites propres à cette série : 60 avis, Sonnet non lancé, le lot de dev (5 avis) saturé à 1,0 ; la référence est tirée du même fichier que la page publiée, ce n'est pas une vérité indépendante. Dans cette copie, les dates des commits sont celles de la publication ; le gel précède les appels dans le dépôt d'origine, et `batch.require_freeze` refuse tout appel sur le jeu de test sans gel commité.

## Seconde série : 500 avis nouveaux (v2)

Protocole gelé avant le premier appel (`docs/FREEZE-v2.md`, commit de gel `30818623188ff9ed35d6826d01c9fd6e2fbee22e`). 500 avis nouveaux (JOUE 200, FNS 175, MAPA 125), publiés du 16 au 24 novembre 2026, aucun commun avec la première série. Même consigne et même schéma, effort `low`, tarif lot. Rapport complet : `reports/results-v2.md` ; reconstruction par `uv run python -m boamp_eval.report_v2`.

| Modèle | Score dur, 500 avis [IC 95 %] | Coût, 500 avis (USD) |
|---|---|---|
| Haiku 5.5 | 0,939 [0,924 ; 0,954] | 0,0616 |
| Sonnet 5.5 | 0,943 [0,928 ; 0,958] | 1,0365 |
| Opus 5.5 | 0,953 [0,939 ; 0,967] | 2,0832 |

Différences appariées, IC à 98,33 % (règle de décision fixée d'avance) : Opus moins Haiku +0,014 [+0,003 ; +0,025], établi. Opus moins Sonnet +0,010 [-0,000 ; +0,022] et Sonnet moins Haiku +0,004 [-0,007 ; +0,014] : non établis. L'écart est petit et vaut pour ce jeu, ce rendu, cette consigne et cette métrique. `criteres` reste le champ faible (0,720, 0,734, 0,776). Coût des trois lots : 3,1813 $ (4,6099 $ pour le projet à la fin de cette série ; 6,6524 $ avec la v3, registre `data/costs-ledger.json`).

## Première série : 100 avis (v1)

Tous les chiffres viennent de `reports/results-2026-11.md`, généré depuis `data/runs/`. Même prompt, même schéma et même `max_tokens` (4096) pour les trois modèles, effort `low`, tarif lot.

Le score dur est la moyenne des champs qui ne se recopient pas depuis l'entrée : date limite, montant, critères, CPV et lieu. Intervalles à 95 % entre crochets.

| Modèle | Dev (80 avis) | Hold-out (20 avis) | Coût par avis (dev, USD) |
|---|---|---|---|
| Haiku 5.5 | 0,852 [0,803 ; 0,900] | 0,896 [0,800 ; 0,988] | 0,00014 |
| Sonnet 5.5 | 0,864 [0,808 ; 0,920] | 0,909 [0,800 ; 1,000] | 0,00254 |
| Opus 5.5 | 0,917 [0,863 ; 0,967] | 0,859 [0,700 ; 1,000] | 0,00507 |

Tous les intervalles se recouvrent, sur le dev comme sur le hold-out, et l'ordre change d'un jeu à l'autre. Aucun classement n'est établi.

Par champ sur le dev, `criteres` est le point faible : Haiku 0,316, Sonnet 0,421, Opus 0,632 (19 avis). Les autres champs durs restent entre 0,94 et 1,00 pour les trois modèles.

Effort par défaut. Après avoir lu les résultats ci-dessus, j'ai relancé Sonnet à son effort par défaut (`high`) et Opus au sien (`medium`), sur le dev seulement, avec le même prompt.

| Modèle | Effort | Score dur (dev) | `criteres` | Coût par avis (USD) |
|---|---|---|---|---|
| Sonnet 5.5 | low | 0,864 [0,808 ; 0,920] | 0,421 | 0,00254 |
| Sonnet 5.5 | défaut (high) | 0,864 [0,808 ; 0,921] | 0,421 | 0,00274 |
| Opus 5.5 | low | 0,917 [0,863 ; 0,967] | 0,632 | 0,00507 |
| Opus 5.5 | défaut (medium) | 0,916 [0,856 ; 0,969] | 0,684 | 0,00585 |

Plus d'effort coûte 8 à 15 % de plus et ne change aucun score au-delà des intervalles.

Dépense totale en appels d'API pour tout le projet : 1,42 $ (essai initial et passages à l'effort par défaut compris).

### D'où viennent les erreurs sur les critères

`reports/analyse-erreurs.md` classe chaque mauvaise réponse à partir des réponses enregistrées, sans nouvel appel. Sur le dev, `criteres` a une référence pour 19 avis (13 JOUE, 6 MAPA).

L'essentiel des erreurs tient au format. Pour les avis JOUE, mon rendu de l'entrée ajoute le type du critère après chaque libellé, par exemple « Prix (prix) » ou « Valeur technique (qualité) ». Le prompt demande de recopier les valeurs telles qu'écrites, donc beaucoup de réponses gardent le suffixe, et la métrique exige un libellé identique. Haiku l'a fait sur 12 avis sur 19, Sonnet sur 10, Opus sur 6. Une fois le suffixe retiré, les trois modèles obtiennent 0,947 sur ce champ. Les 0,053 restants correspondent à un seul avis, le 26-108247.

Cet avis compte 250 lots. La liste JSON des lots dépasse `max_tokens` : les trois modèles sont coupés net et la réponse est inutilisable. C'est pareil à l'effort par défaut. Je n'ai pas touché aux paramètres figés pour le récupérer.

L'écart de 0,316 à 0,632 sur `criteres` mesure donc surtout la fidélité avec laquelle chaque modèle recopie un libellé que mon format d'entrée avait décoré. Il dit peu de choses sur la lecture des critères d'attribution. J'ai gardé la métrique figée pour les chiffres principaux et je donne le chiffre sans suffixe à côté, comme lecture faite après coup.

## Limites

- L'entrée est reconstruite depuis les champs structurés. Le texte officiel de l'avis n'était pas disponible : le modèle lit un rendu français généré depuis le JSON qui fournit aussi la référence, pas l'avis tel que publié.
- La tâche est donc en partie circulaire. L'objet, l'acheteur et les titres de lots sont recopiés presque mot pour mot. Ils sont comptés à part (annexe du rapport) et exclus du score principal.
- L'échantillon couvre onze semaines de l'automne 2026, avec des quotas que j'ai choisis (40/35/25), pas les proportions réelles des avis.
- Les effectifs sont faibles. 80 avis au dev, 20 au hold-out (JOUE 8, FNS 7, MAPA 5), et seulement 19 et 5 pour `criteres`. Aucune conclusion par famille n'est possible.
- Les intervalles se recouvrent. Je n'affirme la supériorité d'aucun modèle.
- L'effort `low` est un choix de protocole pour une comparaison équitable. Le passage à l'effort par défaut ne porte que sur Sonnet et Opus, au dev.
- La référence est la partie structurée de chaque avis. Pour FNS et MAPA, les montants et critères présents seulement en texte libre n'y figurent pas et sont exclus du score.
- Le masquage repose sur des motifs et sur les champs de contact de chaque avis. Un nom de personne sans civilité et hors de ces champs peut subsister.
- Le hold-out a été passé une seule fois, après le gel (`docs/FREEZE.md`). Il ne doit plus servir à régler quoi que ce soit.

## Organisation

```
src/boamp_eval/   code (collecte, rendu, masquage, métriques, client de lots, rapport)
data/             dev.jsonl, holdout.jsonl, manifeste, réponses brutes (runs/), registre des coûts
docs/             sources, métriques, gel, coûts
reports/          rapport généré et analyse d'erreurs
tests/            tests, sans réseau
```

## Licence

Le code est sous licence MIT (`LICENSE`).

Le jeu de données (`data/dev.jsonl`, `data/holdout.jsonl`) est dérivé d'avis du BOAMP.

Source : BOAMP, DILA (Premier ministre). Données interrogées par l'API du BOAMP le 18 novembre 2026, publiées sur https://www.data.gouv.fr/datasets/boamp. Licence Ouverte / Open Licence, version 1.0 (identifiant `fr-lo` sur data.gouv.fr, texte : https://www.etalab.gouv.fr/wp-content/uploads/2014/05/Licence_Ouverte.pdf). Dernière mise à jour de la fiche du jeu : 12 novembre 2026.

Les fichiers sont une sélection modifiée : rendu en texte, champs de référence extraits, données personnelles masquées. Ce ne sont pas les avis officiels, et la DILA ne les cautionne ni ne les garantit. Voir `data/NOTICE.md`.
