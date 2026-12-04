"""Petit module de gestion de panier d'achat."""


def ajouter_article(nom, prix, quantite=1, panier=None):
    """Ajoute un article à un panier.

    Le panier est une liste de dictionnaires ``{"nom", "prix", "quantite"}``.
    Si aucun panier n'est fourni, un nouveau panier (liste vide) est créé à
    chaque appel. Sinon, le panier passé est modifié sur place et renvoyé.

    Les vérifications ont lieu avant l'ajout : un article refusé n'est pas
    ajouté et le panier passé reste inchangé.

    Paramètres :
        nom (str) : nom de l'article.
        prix (int | float) : prix unitaire, positif ou nul.
        quantite (int) : nombre d'unités, au moins 1. Vaut 1 par défaut.
        panier (list | None) : panier à compléter. ``None`` (défaut) crée
            un nouveau panier.

    Renvoie :
        list : le panier contenant l'article ajouté (le même objet que
        ``panier`` s'il a été fourni).

    Lève :
        ValueError : si ``prix < 0`` ou si ``quantite < 1``.
    """
    if prix < 0:
        raise ValueError("le prix ne peut pas être négatif")
    if quantite < 1:
        raise ValueError("la quantité doit être au moins 1")
    if panier is None:
        panier = []
    panier.append({"nom": nom, "prix": prix, "quantite": quantite})
    return panier


def total(panier):
    """Calcule le montant total d'un panier.

    Paramètres :
        panier (list) : panier tel que construit par ``ajouter_article``.

    Renvoie :
        int | float : somme de ``prix * quantite`` sur toutes les lignes ;
        0 pour un panier vide.
    """
    somme = 0
    for i in range(len(panier)):
        article = panier[i]
        somme += article["prix"] * article["quantite"]
    return somme


def appliquer_remise(montant, pourcentage):
    """Applique une remise en pourcentage à un montant.

    Paramètres :
        montant (int | float) : montant avant remise.
        pourcentage (int | float) : taux de remise, entre 0 et 100 inclus.

    Renvoie :
        float : montant après remise, soit
        ``montant - montant * pourcentage / 100``.

    Lève :
        ValueError : si ``pourcentage`` n'est pas dans l'intervalle [0, 100].
    """
    if not 0 <= pourcentage <= 100:
        raise ValueError("le pourcentage doit être compris entre 0 et 100")
    return montant - montant * pourcentage / 100


def prix_moyen(panier):
    """Calcule le montant moyen par ligne du panier.

    La moyenne est faite par ligne, pas par unité : c'est le total du panier
    divisé par le nombre de lignes, sans tenir compte des quantités. Par
    exemple, une ligne à 10 x 1 et une ligne à 5 x 2 donnent 20 / 2 = 10.

    Paramètres :
        panier (list) : panier tel que construit par ``ajouter_article``.

    Renvoie :
        int | float : ``total(panier) / len(panier)`` ; 0 pour un panier vide.
    """
    if not panier:
        return 0
    return total(panier) / len(panier)


def commande_sql(client):
    """Prépare la requête SQL des commandes d'un client.

    Renvoie une requête paramétrée et ses paramètres, et non une chaîne SQL
    complète : le nom du client n'est jamais inséré dans le texte de la
    requête, ce qui évite les injections SQL et les erreurs sur les
    apostrophes. Le résultat se passe directement à ``execute`` :

        cursor.execute(*commande_sql(client))

    Paramètres :
        client (str) : nom du client.

    Renvoie :
        tuple : ``(requete, parametres)``, où ``requete`` est
        ``"SELECT * FROM commandes WHERE client = ?"`` (marqueur ``?``, style
        sqlite3) et ``parametres`` vaut ``(client,)``.
    """
    return "SELECT * FROM commandes WHERE client = ?", (client,)
