# Gel v4 (2026-11-30), avant tout appel API de la série v4

Ce fichier est commité et poussé avant le moindre appel API de la série v4, dev compris (garde `batch.require_freeze` sur `v4-test`). Prompt, schéma, notation, règle de décision et jeux de données sont figés ici. Aucun choix n'est fait après avoir vu un résultat.

## Tâche
Le modèle reçoit un avis initial (JOUE, eForms) et le rectificatif qui le modifie. Il rend l'état final (date limite, objet, lots avec titre, valeur et critères) et la liste des modifications (champs modifiés, lots ajoutés, supprimés, modifiés).

## Protocole figé
- Source : API BOAMP (DILA), rectificatifs JOUE du 2026-09-01 au 2026-11-29, un seul lien vers un avis initial, XML DILA des deux avis (voir `docs/sources.md`). Graine de tirage `boamp-v4-20261130` (clé : sha256 graine + identifiant du rectificatif), parcours à passage unique, `data/manifest-v4.json`.
- Éligibilité : au plus 30 lots, texte cumulé au plus 60 000 caractères, avis eForms lisibles. Données personnelles masquées (`boamp_eval.pii`), contrôle `assert_no_pii`.
- Jeux : `data/v4-dev.jsonl` (4 paires : 2 « date limite seule », 2 « autre changement ») et `data/v4-test.jsonl` (60 paires : 30 « date limite seule », 30 « autre changement »), disjoints. Strates fixées avant les appels : le score global ne reflète pas la répartition réelle (environ 94 % de reports de date limite).
- Vérité : champs eForms du rectificatif pour l'état final ; différence structurée entre les deux XML pour les modifications (atomes `champ:*`, `ajout:*`, `supp:*`, `mod:*`).
- Métrique : `v4_global` (`v4_task.py`) = moyenne de `etat_final` (date exacte, objet normalisé, lots notés comme en v3) et `modifications` (F1 sur les atomes, vide contre vide = 1).
- Modèles : Haiku 5.5, Sonnet 5.5, Opus 5.5. Effort `low`, `max_tokens` 10000, Message Batches API (tarif lot), cache de prompt, un seul passage par modèle sur le test, aucun re-passage.
- Dev : 4 paires, usage technique seulement (schéma accepté, lecture des réponses). Exclu de tous les résultats. Toute modification du prompt, du schéma ou de la notation après le dev fait l'objet d'un avenant commité et poussé avant les appels de test.
- Règle de décision : différence appariée de `v4_global` sur les mêmes paires, bootstrap apparié, 10 000 tirages, graine 20261118, trois comparaisons prévues (Haiku-Sonnet, Haiku-Opus, Sonnet-Opus), correction de Bonferroni : IC à 98,33 % (alpha 0,05 / 3). Écart établi si l'IC exclut 0 ; sinon « pas de différence démontrée ». Rapportés aussi, sans test : l'état final et les modifications séparément, les deux strates, les inventions.
- Plafond : arrêt avant 15 $ cumulés (garde de budget). Cumul avant la série : 6,6524 $.

## Note honnête
- Le rectificatif JOUE est un avis complet : l'état final se lit dans le rectificatif seul. Seule la partie « modifications » exige de croiser les deux documents.
- Les modifications de texte libre ou de documents de consultation ne sont pas dans la vérité.
- Le test peut ne rien départager. Ce résultat, égalité comprise, sera publié tel quel ; aucune paire ne sera retirée ou ajoutée après coup.

## Empreintes (SHA-256)
| Élément | SHA-256 |
|---|---|
| `SYSTEM_PROMPT_V4` (`v4_task.py`) | `0e64fcbe7bb89743d1c848fe09034ee7ba88b791d4ccb38abd37c47694bf65e0` |
| `SCHEMA_V4` (JSON trié) | `095fff0ca15948a5b4467e212953c9378ecff322ad0cffed426d791ec5a349c6` |
| `v4_task.py` (notation) | `3e6961c5398ccb7602d0945acb543f44ea58680b8fa5b83dc2b180f0d36a24d8` |
| `v4_pairs.py` | `37a0198172a476ef9c6bcc2f08e7ff9c19e350ff456632c650918e3a9f173f69` |
| `v4_build.py` | `253fd695565dce3a8e7794be39103798cd0064734860ad8cc8bdc2d0f6d71ff3` |
| `v4_run.py` | `61ce3c6b05745cafef09efc5ff2cfe7f33d4f341833196799790b84c4565dc7d` |
| `report_v4.py` | `4f1dba6e2e9b92b957c6e554f2c90d5e3b4e68df4ac2c141f27b8261dd747b8f` |
| `reports/analyse_v4.py` | `aec4c4afbc5f87aebed671b193ee2a2247acca7b757f1c1699db04f3af5db5b5` |
| `report.py` (bootstrap) | `ce06c7e6363161c3e3d1ae23c1d442dcaaab90c1c3a158b43d75e17f45e0651b` |
| `batch.py` | `a9c4f0b6b54f668a81edd5d01a6a328d838c510edf672d1a357d8e89b02d05e4` |
| `costs.py` | `b74877caa83100d6eb6d0c1037755604ddb8dbede1c26d38338c8efa2e8f7e7a` |
| `data/v4-test.jsonl` | `2dd78ad19b5996b3df7d8eba04def1c24eeccaac7c2388a05a9cc49a92b86eed` |
| `data/v4-dev.jsonl` | `bc856f513b1679bd0f16c2813671d41798993e03238ff34b779f1174625e8dba` |

## Avenant 1 (2026-11-30, après le dev, avant tout appel de test)
Le dev (4 paires, 3 modèles, 0,1235 $, 0 erreur, `v4_global` 0,975 / 1,0 / 1,0) n'a conduit à aucun changement de prompt, de schéma, de notation, de données ou de règle de décision. Seul changement : la garde de budget de `v4_run.submit`. Elle estimait la sortie au pire cas (`max_tokens` 10000 par paire), ce qui ferait refuser Opus (7,77 $ estimés contre un coût réel attendu d'environ 1 à 2 $). Elle estime désormais la sortie à `GUARD_OUTPUT_TOKENS` = 3000 par paire (dev : 254 à 399 jetons de sortie par paire). `max_tokens` reste 10000 pour les requêtes. Le plafond de 15 $ est inchangé et vérifié sur le coût réel après chaque modèle (un modèle à la fois).

| Élément | SHA-256 |
|---|---|
| `v4_run.py` (remplace l'empreinte ci-dessus) | `6352312e8cc9822758b3176a9cac56b33cb1d1366844f0d043386cec77cd2bde` |

## Avenant 2 (2026-11-30, avant tout appel de test)
Les noms de lots du dev v4 (`dev-*`) entraient en collision avec des fichiers v3 de `data/runs/` ; les fichiers v3 sont restaurés et les lots v4 sont enregistrés sous `v4-dev-*` et `v4-test-*`. `reports/analyse_v4.py` lit donc `v4-test-<modèle>`. Rien d'autre ne change.

| Élément | SHA-256 |
|---|---|
| `reports/analyse_v4.py` (remplace l'empreinte ci-dessus) | `23454575b049f684ee082f01139df6bc61e7c8c88eff2b420e2356cfbdabbe23` |

## Avenant 3 (2026-12-01, avant tout appel du 2e passage)
Décision du propriétaire (01/12) : un 2e passage de contrôle de la série `v4-test`, pour vérifier si l'écart établi au 1er passage (Sonnet - Haiku, +4,8 points, IC à 98,33 % de +1,5 à +8,5) tient, et si Opus - Sonnet bouge. Cet avenant lève, pour ce seul contrôle, la clause « un seul passage par modèle, aucun re-passage » du protocole.

Identique au 1er passage : les 60 paires de `data/v4-test.jsonl`, `SYSTEM_PROMPT_V4`, `SCHEMA_V4`, la notation (`v4_task.py`), les modèles (Haiku 5.5, Sonnet 5.5, Opus 5.5), l'effort `low`, `max_tokens` 10000, la Message Batches API. Aucun code, aucune donnée ni empreinte ci-dessus ne change.

Lots : `v4-test2-haiku`, `v4-test2-sonnet`, `v4-test2-opus` (les lots `v4-test-*` et v3 ne sont jamais écrasés). Budget : registre à 9,1829 $ / 15 $ avant le 2e passage, coût attendu environ 2,5 $ (1er passage : 2,4071 $) ; arrêt et signal BUDGET avant tout appel qui ferait dépasser 15 $ (garde de `v4_run.submit`).

Rapport, fixé ici avant de voir un chiffre :
- Le 2e passage est rapporté seul, dans le même format que le 1er (scores, IC 95 %, trois écarts appariés à IC 98,33 % Bonferroni, parties, strates, inventions).
- Moyenne des deux passages : pour chaque modèle et chaque paire, moyenne des deux `v4_global` (et de `etat_final` et `modifications` pour les parties) ; mêmes écarts appariés sur ces moyennes par paire, mêmes IC (bootstrap apparié, 10 000 tirages, graine 20261118, Bonferroni sur 3 comparaisons).
- Critère « l'écart tient » : l'IC à 98,33 % du 2e passage seul, pour Sonnet - Haiku, exclut 0 dans le même sens qu'au 1er passage (Sonnet au-dessus). Même lecture pour Opus - Sonnet et Haiku - Opus : on dit seulement si l'IC exclut 0 ou non, et dans quel sens.
- Variabilité entre passages, par modèle : part des 60 paires dont le `v4_global` diffère entre les deux passages (différence absolue supérieure à 1e-9), écart moyen absolu par paire, et nombre de paires qui montent et qui baissent.
- Aucun autre choix après avoir vu les chiffres : le résultat est publié tel quel, écart disparu ou non. Le script d'analyse du 2e passage (`reports/analyse_v4_pass2.py`) est un nouveau fichier qui réutilise `report_v4` et `v4_task` sans les modifier.
