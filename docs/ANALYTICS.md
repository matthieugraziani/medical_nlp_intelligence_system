# Indicateurs et tendances de veille

## Indicateurs disponibles

Le tableau de bord agrège la base SQLite pour afficher :
- le nombre total de notices et le nombre de sources représentées ;
- le nombre de notices possédant au moins un document associé ;
- la répartition des notices par source ;
- la répartition par priorité heuristique ;
- la répartition des types d'étude identifiés ;
- une tendance mensuelle pour une source sélectionnée.

## Interprétation temporelle

Les séries temporelles sont calculées séparément par source. Une date PubMed
correspond à une date de publication, tandis que ClinicalTrials.gov expose ici
la date de début d'étude. Les flux réglementaires peuvent utiliser leur date de
publication ou de mise à jour. Ces séries ne doivent donc pas être additionnées
ou comparées directement comme une chronologie commune.

Les dates non reconnues sont exclues des graphiques mensuels, mais les notices
restent présentes dans les autres indicateurs et dans la base.

## Limites statistiques

Les graphiques décrivent uniquement les notices collectées et conservées dans
la base locale. Ils ne mesurent pas la prévalence d'une maladie, la qualité des
preuves, l'efficacité d'un traitement ni la totalité de la littérature publiée.
La couverture dépend de la requête, des limites de collecte et de la disponibilité
des sources.
