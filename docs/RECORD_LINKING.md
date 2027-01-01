# Rapprochement des documents

## Objectif

Le moteur relie des notices issues de sources différentes lorsqu'elles partagent
au moins un identifiant de concept médical produit par le NLP et au moins un
terme lexical commun dans le titre ou le résumé.

## Méthode

- Les paires provenant de la même source sont ignorées.
- Les dates ne sont pas utilisées : une date de publication PubMed et une date
  de début d'essai ne représentent pas le même événement.
- Le score sert uniquement à ordonner les rapprochements candidats.
- Jusqu'à cinq documents associés sont conservés par notice.
- Les raisons affichent les concepts et termes communs qui ont déclenché le lien.

## Limites

Un lien documentaire ne prouve pas qu'un essai valide une publication, qu'un
traitement est efficace, ni qu'un résultat est causal. Les rapprochements sont
lexicaux et dépendent du lexique NLP. Ils doivent être vérifiés par un humain.
Aucun graphe de connaissance clinique ni relation thérapeutique n'est inféré.
