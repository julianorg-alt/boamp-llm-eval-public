# Résultats v4, 2e passage de contrôle (2026-12-01)

Protocole : `docs/FREEZE-v4.md`, avenant 3, fixé avant les appels. Mêmes 60 paires, même consigne, même schéma, même notation, effort `low`, Batches API ; lots `v4-test2-*`. Le 1er passage est dans `reports/results-v4.md`. Rapport généré par `reports/analyse_v4_pass2.py`.

## 2e passage seul : scores (moyenne par paire, IC 95 % bootstrap)

| Modèle | `v4_global` | IC 95 % | État final | Modifications | Erreurs | Coût (lot) |
|---|---|---|---|---|---|---|
| Haiku 5.5 | 0,877 | 0,835 à 0,916 | 0,891 | 0,864 | 0 | 0,0404 $ |
| Sonnet 5.5 | 0,916 | 0,872 à 0,953 | 0,923 | 0,910 | 0 | 0,7821 $ |
| Opus 5.5 | 0,910 | 0,865 à 0,948 | 0,921 | 0,898 | 0 | 1,5923 $ |

## 2e passage seul : écarts appariés (IC à 98,33 %, Bonferroni sur 3 comparaisons)

| Comparaison | Partie | Écart | IC à 98,33 % | Verdict |
|---|---|---|---|---|
| Haiku 5.5 - Opus 5.5 | `v4_global` | -0,0326 | -0,0679 à +0,0017 | pas de différence démontrée |
| Haiku 5.5 - Sonnet 5.5 | `v4_global` | -0,0390 | -0,0766 à -0,0020 | écart établi |
| Opus 5.5 - Sonnet 5.5 | `v4_global` | -0,0063 | -0,0213 à +0,0046 | pas de différence démontrée |
| Haiku 5.5 - Opus 5.5 | état final | -0,0306 | -0,0556 à -0,0093 | écart établi |
| Haiku 5.5 - Sonnet 5.5 | état final | -0,0319 | -0,0583 à -0,0083 | écart établi |
| Opus 5.5 - Sonnet 5.5 | état final | -0,0014 | -0,0236 à +0,0176 | pas de différence démontrée |
| Haiku 5.5 - Opus 5.5 | modifications | -0,0347 | -0,0903 à +0,0235 | pas de différence démontrée |
| Haiku 5.5 - Sonnet 5.5 | modifications | -0,0460 | -0,1027 à +0,0142 | pas de différence démontrée |
| Opus 5.5 - Sonnet 5.5 | modifications | -0,0113 | -0,0303 à +0,0000 | pas de différence démontrée |

## L'écart du 1er passage tient-il ? (critère de l'avenant 3 : IC du 2e passage exclut 0, même sens)

| Comparaison (`v4_global`) | 1er passage | 2e passage | Tient |
|---|---|---|---|
| Haiku 5.5 - Opus 5.5 | -0,0265 (-0,0700 à +0,0177) | -0,0326 (-0,0679 à +0,0017) | sans objet : pas établi au 1er passage |
| Haiku 5.5 - Sonnet 5.5 | -0,0476 (-0,0848 à -0,0154) | -0,0390 (-0,0766 à -0,0020) | oui |
| Opus 5.5 - Sonnet 5.5 | -0,0210 (-0,0572 à +0,0058) | -0,0063 (-0,0213 à +0,0046) | sans objet : pas établi au 1er passage |

## Moyenne des deux passages par paire : scores (IC 95 % bootstrap)

| Modèle | `v4_global` | IC 95 % | État final | Modifications | Erreurs |
|---|---|---|---|---|---|
| Haiku 5.5 | 0,875 | 0,833 à 0,914 | 0,893 | 0,857 | 0 |
| Sonnet 5.5 | 0,918 | 0,878 à 0,953 | 0,921 | 0,915 | 0 |
| Opus 5.5 | 0,904 | 0,860 à 0,943 | 0,919 | 0,890 | 0 |

## Moyenne des deux passages par paire : écarts appariés (IC à 98,33 %)

| Comparaison | Partie | Écart | IC à 98,33 % | Verdict |
|---|---|---|---|---|
| Haiku 5.5 - Opus 5.5 | `v4_global` | -0,0296 | -0,0649 à +0,0058 | pas de différence démontrée |
| Haiku 5.5 - Sonnet 5.5 | `v4_global` | -0,0433 | -0,0770 à -0,0128 | écart établi |
| Opus 5.5 - Sonnet 5.5 | `v4_global` | -0,0137 | -0,0355 à +0,0031 | pas de différence démontrée |
| Haiku 5.5 - Opus 5.5 | état final | -0,0264 | -0,0491 à -0,0074 | écart établi |
| Haiku 5.5 - Sonnet 5.5 | état final | -0,0285 | -0,0537 à -0,0062 | écart établi |
| Opus 5.5 - Sonnet 5.5 | état final | -0,0021 | -0,0245 à +0,0181 | pas de différence démontrée |
| Haiku 5.5 - Opus 5.5 | modifications | -0,0328 | -0,0900 à +0,0289 | pas de différence démontrée |
| Haiku 5.5 - Sonnet 5.5 | modifications | -0,0580 | -0,1091 à -0,0115 | écart établi |
| Opus 5.5 - Sonnet 5.5 | modifications | -0,0253 | -0,0591 à -0,0016 | écart établi |

## Variabilité entre passages (60 paires, `v4_global`)

| Modèle | Paires dont le score change | Écart absolu moyen par paire | Paires en hausse | Paires en baisse |
|---|---|---|---|---|
| Haiku 5.5 | 13 sur 60 (22 %) | 0,0296 | 8 | 5 |
| Sonnet 5.5 | 3 sur 60 (5 %) | 0,0095 | 2 | 1 |
| Opus 5.5 | 3 sur 60 (5 %) | 0,0164 | 2 | 1 |

## 2e passage : par strate (moyenne de `v4_global`)

| Strate | Paires | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
|---|---|---|---|---|
| date limite seule | 30 | 0,963 | 0,973 | 0,974 |
| au moins un autre changement | 30 | 0,792 | 0,859 | 0,846 |

## 2e passage : inventions et erreurs de modifications (totaux sur 60 paires)

| Modèle | Lots inventés | Dates inventées | Modifications fausses | Modifications omises |
|---|---|---|---|---|
| Haiku 5.5 | 0 | 3 | 19 | 23 |
| Sonnet 5.5 | 0 | 3 | 7 | 18 |
| Opus 5.5 | 0 | 3 | 11 | 18 |

## Limites

- Deux passages sur les mêmes 60 paires : ils mesurent la variabilité des réponses du modèle, pas une nouvelle population d'avis. La moyenne des deux passages réduit le bruit de réponse, pas le bruit d'échantillonnage des paires.
- Les IC de la moyenne des deux passages supposent les paires indépendantes ; ils ne comptent pas deux fois les 60 paires.
- Mêmes limites que le 1er passage (`reports/results-v4.md`) : rectificatif complet, strates fixées, vérité tirée du même XML DILA.
- Coût du 2e passage : 2,4148 $.
