# Classement explicable de la veille médicale

Le flux unifié attribue désormais à chaque notice un score de priorité de 0 à 100,
accompagné d'un libellé et de raisons lisibles.

## Pondération

| Signal | Maximum |
|---|---:|
| Couverture des termes de la requête dans la notice | 40 |
| Couverture des termes de la requête dans le titre | 20 |
| Concepts médicaux détectés par le lexique | 20 |
| Thématiques détectées par le pipeline NLP | 15 |
| Résumé ou texte source disponible | 5 |
| **Total** | **100** |

Les catégories sont : Très élevée (80–100), Élevée (60–79), Modérée (35–59)
et Faible (0–34).

## Interprétation et limites

Ce score sert uniquement à prioriser la lecture par rapport à la requête de veille.
Il ne mesure ni la qualité méthodologique d'une étude, ni le niveau de preuve,
ni la sécurité d'un dispositif, ni la pertinence pour un patient. Il ne s'agit pas
d'une probabilité. Les règles et pondérations sont déterministes et explicites ;
elles devront être évaluées sur un corpus annoté représentatif avant toute
utilisation opérationnelle à fort enjeu.

Les raisons du score sont conservées dans chaque enregistrement JSON sous
`priority_reasons`. Les champs `priority_score` et `priority_label` permettent
un tri et un filtrage dans les futurs tableaux de bord.


## Type d'étude détecté

Les publications PubMed et les prépublications scientifiques reçoivent également une
catégorie descriptive de type d'étude (par exemple méta-analyse, revue systématique,
essai randomisé, cohorte, étude diagnostique ou prépublication). PubMed fournit ses
types de publication structurés lorsqu'ils sont disponibles ; des règles lexicales
explicables complètent ces métadonnées. Les notices ClinicalTrials.gov sont identifiées
comme enregistrements de registre.

Cette catégorie n'est **pas** un niveau de preuve, une note de qualité méthodologique,
une évaluation du risque de biais ni une recommandation clinique. En cas d'information
insuffisante, le système retourne « Type non déterminé » au lieu de deviner.
