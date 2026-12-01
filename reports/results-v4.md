# Résultats v4 : avis initial + rectificatif (2026-11-30)

Protocole gelé avant les appels : `docs/FREEZE-v4.md`. Jeu `data/v4-test.jsonl` (60 paires), Haiku 5.5, Sonnet 5.5 et Opus 5.5, effort `low`, Batches API, un passage par modèle. Rapport généré par `reports/analyse_v4.py`.

## Scores (moyenne par paire, IC 95 % bootstrap)

| Modèle | `v4_global` | IC 95 % | État final | Modifications | Erreurs | Coût (lot) | $ par paire |
|---|---|---|---|---|---|---|---|
| Haiku 5.5 | 0,873 | 0,828 à 0,914 | 0,895 | 0,850 | 0 | 0,0405 $ | 0,00067 $ |
| Sonnet 5.5 | 0,920 | 0,882 à 0,953 | 0,920 | 0,921 | 0 | 0,7801 $ | 0,01300 $ |
| Opus 5.5 | 0,899 | 0,852 à 0,940 | 0,917 | 0,881 | 0 | 1,5865 $ | 0,02644 $ |

## Écarts appariés (IC à 98,33 % : Bonferroni sur 3 comparaisons)

| Comparaison | Partie | Écart | IC | Verdict |
|---|---|---|---|---|
| Haiku 5.5 - Opus 5.5 | `v4_global` | -0,0265 | -0,0700 à +0,0177 | pas de différence démontrée |
| Haiku 5.5 - Sonnet 5.5 | `v4_global` | -0,0476 | -0,0848 à -0,0154 | écart établi |
| Opus 5.5 - Sonnet 5.5 | `v4_global` | -0,0210 | -0,0572 à +0,0058 | pas de différence démontrée |
| Haiku 5.5 - Opus 5.5 | état final | -0,0222 | -0,0454 à -0,0037 | écart établi |
| Haiku 5.5 - Sonnet 5.5 | état final | -0,0250 | -0,0500 à -0,0032 | écart établi |
| Opus 5.5 - Sonnet 5.5 | état final | -0,0028 | -0,0269 à +0,0190 | pas de différence démontrée |
| Haiku 5.5 - Opus 5.5 | modifications | -0,0308 | -0,1060 à +0,0497 | pas de différence démontrée |
| Haiku 5.5 - Sonnet 5.5 | modifications | -0,0701 | -0,1300 à -0,0194 | écart établi |
| Opus 5.5 - Sonnet 5.5 | modifications | -0,0393 | -0,1010 à +0,0024 | pas de différence démontrée |

## Par strate (moyenne de `v4_global`)

| Strate | Paires | Haiku 5.5 | Sonnet 5.5 | Opus 5.5 |
|---|---|---|---|---|
| date limite seule | 30 | 0,966 | 0,973 | 0,974 |
| au moins un autre changement | 30 | 0,779 | 0,867 | 0,824 |

## Inventions et erreurs de modifications (totaux sur 60 paires)

| Modèle | Lots inventés | Dates inventées | Modifications fausses | Modifications omises |
|---|---|---|---|---|
| Haiku 5.5 | 0 | 3 | 13 | 35 |
| Sonnet 5.5 | 0 | 3 | 7 | 17 |
| Opus 5.5 | 0 | 3 | 8 | 22 |

## Limites

- Le rectificatif est un avis complet : l'état final se lit dans le rectificatif seul ; seule la partie « modifications » demande de croiser les deux textes.
- 60 paires, une seule série, un passage par modèle, aucune paire écartée après coup. Strates fixées avant les appels (30 date limite seule, 30 autres changements) : les scores globaux ne reflètent pas la répartition réelle (94 % de reports de date limite).
- Le script d'analyse a été modifié après les appels pour le seul format des nombres (virgule décimale) ; aucun calcul n'a changé (empreinte du gel : avenant 2).
- Vérité tirée des champs eForms du même fichier XML DILA dont est tiré le texte publié ; les changements de texte libre ou de documents de consultation ne sont pas dans la vérité.
