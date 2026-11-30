# Gel v3 (2026-11-30), avant tout appel sur le jeu de test

Ce fichier est commité avant le moindre appel API sur `data/v3-test.jsonl` (garde `batch.require_freeze`). Rien de ce qui suit n'est modifié après les appels. Le lot de dev (`data/v3-dev.jsonl`, 5 avis, 3 modèles, 0,2057 $) est disjoint du jeu de test et exclu de tous les résultats.

## Protocole figé
- Jeu : `data/v3-test.jsonl`, 60 avis pré-enregistrés (`data/manifest-v3.json`, graine `boamp-v3-20261130`).
- Métrique : `v3_global` (`v3_task.py`).
- Modèles : Haiku 5.5 et Opus 5.5 (Sonnet 5.5 non lancé dans cette série). Effort `low`, `max_tokens` 10000, Message Batches API (tarif lot), un seul passage par modèle, aucun re-passage.
- Test principal : Haiku contre Opus, différence appariée de `v3_global` sur les mêmes avis ; bootstrap apparié, 10 000 tirages, graine 20261118, alpha 0,05 (une seule comparaison, pas de correction). Écart établi si l'IC à 95 % exclut 0 ; sinon « pas de différence démontrée ».
- Plafond : arrêt avant 15 $ cumulés (garde de budget de `v3_run`).
- Rapportés aussi : coût par avis, erreurs et troncatures, scores par modèle avec IC bootstrap.

## Note honnête
Le dev (5 avis) est saturé : `v3_global` = 1,0 pour les trois modèles, donc il ne départage rien. Le test sur 60 avis peut aussi ne rien départager (plafond de score). Ce résultat, égalité comprise, sera publié tel quel ; aucun avis ne sera retiré ni ajouté après coup.

## Empreintes (SHA-256)
| Élément | SHA-256 |
|---|---|
| `SYSTEM_PROMPT_V3` (`v3_task.py`) | `e6ee75aaf995834d39b87dff0a35c16e9cec4c05f2df258c53bfde8556e96fc9` |
| `SCHEMA_V3` (JSON trié) | `3f5115909522077749db501b102914579235112940db7d2bb53c671a8e4f73d3` |
| `v3_task.py` (notation) | `5c16f63c1584c1cc558fe4ba820206880a0bfc1ea54620d51fe90e3b15bb339b` |
| `v3_avis.py` | `23b12ec278e44064e38184173b628c33536af76dac0a150bd7f00e04a533f7b6` |
| `v3_run.py` | `7d3545ed32e06f8300be4f9c8bcc49de812af057e7bb35180b0b11d84fdb848b` |
| `report_v3.py` | `4862ac72d212cc83b5955b3b9b3c688fbf738a83367119bbf8c0f9ef6083f9be` |
| `report.py` (bootstrap) | `ce06c7e6363161c3e3d1ae23c1d442dcaaab90c1c3a158b43d75e17f45e0651b` |
| `batch.py` | `a9c4f0b6b54f668a81edd5d01a6a328d838c510edf672d1a357d8e89b02d05e4` |
| `costs.py` | `b74877caa83100d6eb6d0c1037755604ddb8dbede1c26d38338c8efa2e8f7e7a` |
| `data/v3-test.jsonl` | `56a95b123aa21fd44045eab9887af10ed335518259ccb7385a946c8bb6e105aa` |
| `data/v3-dev.jsonl` | `e6fb624e404394d70c32728750c93f4d51eebb93d04b56b5f6a73ca7c47de3f4` |

## Précision (avant les appels)
`report.py` fixe `N_BOOT = 2000` par défaut ; le protocole exige 10 000 tirages. L'analyse appelle donc `report.paired_diff_ci(..., n_boot=10000, seed=20261118, alpha=0.05)` explicitement, sans modifier le code gelé.
