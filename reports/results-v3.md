# Résultats v3 (2026-11-30)

Protocole gelé avant les appels : `docs/FREEZE-v3.md`. Jeu `data/v3-test.jsonl` (60 avis), Haiku 5.5 et Opus 5.5, effort `low`, `max_tokens` 10000, Batches API, un passage. Analyse : `reports/analyse_v3.py` (bootstrap apparié 10 000 tirages, graine 20261118, alpha 0,05).

| Modèle | `v3_global` | IC 95 % | Erreurs | Coût (lot) | $ par avis |
|---|---|---|---|---|---|
| Haiku 5.5 | 0,853 | 0,795 à 0,906 | 0 | 0,0451 $ | 0,00075 |
| Opus 5.5 | 0,857 | 0,799 à 0,910 | 0 | 1,7917 $ | 0,02986 |

Écart Opus - Haiku : +0,0037, IC 95 % apparié -0,019 à +0,027. L'IC contient 0 : **pas de différence démontrée**. Opus coûte environ 40 fois plus par avis.

Limites : 60 avis ; le dev (5 avis) était saturé à 1,0 et ne départageait rien ; Sonnet non lancé ; une seule série, aucun re-passage ; aucun avis écarté.
