# Exemple panier

Petit module Python (`panier.py`) de gestion de panier d'achat. Il permet de :

- ajouter des articles à un panier (`ajouter_article`) ;
- calculer le total (`total`) et le montant moyen par ligne (`prix_moyen`) ;
- appliquer une remise en pourcentage (`appliquer_remise`) ;
- préparer une requête SQL paramétrée des commandes d'un client (`commande_sql`).

Un panier est une simple liste de dictionnaires `{"nom", "prix", "quantite"}`.

## Prérequis

Python 3. Aucune dépendance externe.

## Exemple d'utilisation

À lancer depuis le dossier `exemples/panier/` (pour que `import panier` trouve le module) :

```python
import sqlite3

from panier import ajouter_article, appliquer_remise, commande_sql, prix_moyen, total

panier = ajouter_article("pomme", 2, 3)      # crée un nouveau panier
ajouter_article("pain", 4, 1, panier)        # complète le panier existant

print(total(panier))                         # 10  (2 x 3 + 4 x 1)
print(appliquer_remise(total(panier), 10))   # 9.0
print(prix_moyen(panier))                    # 5.0 (moyenne par ligne : 10 / 2)

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE commandes (id INTEGER, client TEXT)")
conn.execute("INSERT INTO commandes VALUES (1, 'alice')")
print(conn.execute(*commande_sql("alice")).fetchall())  # [(1, 'alice')]
conn.close()
```

À savoir :

- `ajouter_article` lève `ValueError` si le prix est négatif ou si la quantité
  est inférieure à 1 ; l'article refusé n'est pas ajouté.
- `appliquer_remise` lève `ValueError` si le pourcentage n'est pas compris
  entre 0 et 100.
- `prix_moyen` ne tient pas compte des quantités et renvoie 0 pour un panier vide.
- `commande_sql` renvoie un tuple `(requête, paramètres)` à passer tel quel à
  `execute` avec `*`, et non une chaîne SQL complète.

## Lancer les tests

Les tests utilisent `unittest` (bibliothèque standard). Depuis le dossier `exemples/panier/` :

```
python -m unittest -v
```

Ou depuis la racine du dépôt :

```
python -m unittest discover -s exemples/panier -v
```

Les deux commandes lancent les 30 tests. `python manage.py test` ne les lance pas.
