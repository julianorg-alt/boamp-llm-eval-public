# Dépense API (plafond 15 $ au total)

Tarifs : `docs/sources.md`. Registre machine : `data/costs-ledger.json` (créé au premier appel réel).

| Date | Épopée | Modèle | Tokens (entrée / sortie / cache) | Batch | $ | Cumul $ |
|---|---|---|---|---|---|---|
| 2026-11-18 | E0 | — | aucun appel API | — | 0,00 | 0,00 |
| 2026-11-18 | E1 | — | aucun appel API | — | 0,00 | 0,00 |
| 2026-11-18 | E2 | claude-haiku-5-5 | 1 751 / 765 / 1 658 écrits + 3 316 lus | non | 0,00080 | 0,00080 |

Cumul : **0,0008 $ / 15 $**.

## Estimations avant lot (E3, 2026-11-18)
Méthode : tokens d'entrée comptés par `POST /v1/messages/count_tokens` (+ 2 000 tokens de marge par avis pour le schéma), sortie = `max_tokens` 4 096 par avis (pire cas, sans cache, sans réflexion mesurée), tarif lot (-50 %). Le pire cas est un majorant : la sortie réelle (essai E2) est de l'ordre de 300 tokens.

| Lot | Avis | Entrée (tokens) | Sortie max (tokens) | Estimé pire cas $ |
|---|---|---|---|---|
| dev Haiku 5.5 | 80 | 365 202 | 327 680 | 0,50 |
| dev Sonnet 5.5 | 80 | 365 202 | 327 680 | 2,00 |
| dev Opus 5.5 | 80 | 365 202 | 327 680 | 4,01 |

Pire cas des 3 lots dev : 6,51 $, plus cumul 0,0008 $, sous le plafond de 15 $. Le hold-out (20 avis x 3 modèles) sera estimé à part avant soumission.

Note : l'estimation Haiku du lot dev (0,50 $) applique le tarif « prompt > 100 000 tokens » à la somme des 80 avis, alors que chaque requête est tarifée seule (docs/sources.md) : majorant très large. Mesuré : 0,0112 $.

## Estimations avant lot hold-out (E3, 2026-11-18, après gel `docs/FREEZE.md`)
Même méthode. 20 avis, 86 035 tokens d'entrée (comptés + marge), 81 920 tokens de sortie max.

| Lot | Estimé pire cas $ |
|---|---|
| hold-out Haiku 5.5 | 0,025 |
| hold-out Sonnet 5.5 | 0,50 |
| hold-out Opus 5.5 | 0,99 |

## Coûts réels E3 (2026-11-18, tarif lot, source : `data/costs-ledger.json`)
| Épopée | Modèle | Lot | Avis | Tokens entrée / sortie / cache lu | $ | $ par avis |
|---|---|---|---|---|---|---|
| E3 | Haiku 5.5 | dev | 80 | 72 562 / 27 106 / 130 982 | 0,0112 | 0,00014 |
| E3 | Sonnet 5.5 | dev | 80 | 72 562 / 24 465 / 130 982 | 0,2035 | 0,00254 |
| E3 | Opus 5.5 | dev | 80 | 72 562 / 24 307 / 130 982 | 0,4054 | 0,00507 |
| E3 | Haiku 5.5 | hold-out | 20 | 12 875 / 5 041 / 31 502 | 0,0022 | 0,00011 |
| E3 | Sonnet 5.5 | hold-out | 20 | 12 875 / 4 404 / 31 502 | 0,0385 | 0,00193 |
| E3 | Opus 5.5 | hold-out | 20 | 12 875 / 4 353 / 31 502 | 0,0766 | 0,00383 |

Cumul (E2 comprise) : **0,7382 $ / 15 $** (303 entrées au registre).

## Passage complémentaire E4 : effort par défaut (2026-11-18, dev seulement, tarif lot, source : `data/costs-ledger.json`)
Pire cas : identique à celui de E3 pour le même `max_tokens` et les mêmes entrées (Sonnet 2,00 $, Opus 4,01 $ ; l'estimation propre à ce lot n'a pas été relancée, `submit` la calcule et applique le garde de budget). Les tokens de réflexion comptent dans `max_tokens`.

| Épopée | Modèle | Effort | Avis | Tokens sortie | $ | $ par avis |
|---|---|---|---|---|---|---|
| E4 | Sonnet 5.5 | high (défaut) | 80 | 27 565 | 0,2190 | 0,00274 |
| E4 | Opus 5.5 | medium (défaut) | 80 | 30 535 | 0,4677 | 0,00585 |

Cumul (E2, E3, E4) : **1,4249 $ / 15 $** (463 entrées au registre).


## v2 (2026-11-25, tarif lot, source : `data/costs-ledger.json`, étiquettes `v2-*`)
| Lot | Avis | $ | $ par avis |
|---|---|---|---|
| mise au point Haiku 5.5 | 30 | 0,0037 | 0,00012 |
| test Haiku 5.5 | 500 | 0,0616 | 0,00012 |
| test Sonnet 5.5 | 500 | 1,0365 | 0,00207 |
| test Opus 5.5 | 500 | 2,0832 | 0,00417 |

Pire cas avant soumission : 73,67 $ (`max_tokens` 8192) ; garde au coût attendu, voir `docs/HANDOFF-v2.md`. Cumul du registre : 4,6099 $ / 15 $.

## v3 dev (2026-11-30, 5 avis, tarif lot, effort `low`, source : `data/costs-ledger.json`, étiquettes `dev-*`)
| Modèle | Avis | $ | $ par avis | v3_global |
|---|---|---|---|---|
| Haiku 5.5 | 5 | 0,0034 | 0,00068 | 1,0 |
| Sonnet 5.5 | 5 | 0,0674 | 0,01348 | 1,0 |
| Opus 5.5 | 5 | 0,1349 | 0,02698 | 1,0 |

Total dev : 0,2057 $. Cumul du registre : **4,8156 $ / 15 $** (reste 10,18 $). Estimation de la série v3-test (n=60, extrapolation x12 du dev, non garantie, les 5 avis du dev ne sont pas forcément représentatifs) : Haiku 0,04 $, Sonnet 0,81 $, Opus 1,62 $ ; Haiku + Opus ≈ 1,66 $, les trois ≈ 2,5 $. Pire cas Haiku + Opus : 7,5 $ (voir HANDOFF).

## v3 test (2026-11-30, 60 avis, tarif lot, effort `low`, source : `data/costs-ledger.json`, étiquettes `test-*`)
| Modèle | Avis | $ | $ par avis | v3_global |
|---|---|---|---|---|
| Haiku 5.5 | 60 | 0,0451 | 0,00075 | 0,853 |
| Opus 5.5 | 60 | 1,7917 | 0,02986 | 0,857 |

Pire cas estimé avant soumission : 0,97 $ (Haiku) et 7,75 $ (Opus). Cumul du registre : **6,6524 $ / 15 $** (reste 8,35 $).

## v4 dev (2026-11-30, 4 paires, tarif lot, effort `low`, source : `data/costs-ledger.json`, étiquettes `dev-*` créées par la série v4, lots `v4-dev-*`)
| Modèle | Paires | $ | $ par paire | v4_global |
|---|---|---|---|---|
| Haiku 5.5 | 4 | 0,0020 | 0,00050 | 0,975 |
| Sonnet 5.5 | 4 | 0,0405 | 0,01013 | 1,0 |
| Opus 5.5 | 4 | 0,0810 | 0,02025 | 1,0 |

Total dev : 0,1235 $ (usage technique, exclu des résultats).

## v4 test (2026-11-30, 60 paires, tarif lot, effort `low`, étiquettes `v4-test-*`)
| Modèle | Paires | $ | $ par paire | v4_global |
|---|---|---|---|---|
| Haiku 5.5 | 60 | 0,0405 | 0,00067 | 0,873 |
| Sonnet 5.5 | 60 | 0,7801 | 0,01300 | 0,920 |
| Opus 5.5 | 60 | 1,5865 | 0,02644 | 0,899 |

Total test : 2,4071 $ ; total v4 : 2,5306 $. Pire cas estimé avant soumission avec `max_tokens` 10000 : 0,97 $ (Haiku), 3,89 $ (Sonnet), 7,77 $ (Opus) ; garde ramenée à 3000 jetons de sortie par paire (avenant 1 du gel). Cumul du registre : **9,1829 $ / 15 $** (reste 5,82 $).

## v4 test, 2e passage de contrôle (2026-12-01, 60 paires, tarif lot, effort `low`, étiquettes `v4-test2-*`)
| Modèle | Paires | $ | $ par paire | v4_global |
|---|---|---|---|---|
| Haiku 5.5 | 60 | 0,0404 | 0,00067 | 0,877 |
| Sonnet 5.5 | 60 | 0,7821 | 0,01304 | 0,916 |
| Opus 5.5 | 60 | 1,5923 | 0,02654 | 0,910 |

Total 2e passage : 2,4148 $ (1er passage : 2,4071 $). Cumul du registre : **11,5978 $ / 15 $** (reste 3,40 $). Avenant 3 du gel commité avant les appels ; garde de budget de `v4_run.submit` inchangée.
