"""Tests du module panier (unittest, bibliothèque standard)."""

import sqlite3
import unittest

from panier import (
    ajouter_article,
    appliquer_remise,
    commande_sql,
    prix_moyen,
    total,
)


class TestAjouterArticle(unittest.TestCase):
    def test_cree_un_panier_avec_l_article(self):
        panier = ajouter_article("pomme", 2.5, 3)
        self.assertEqual(panier, [{"nom": "pomme", "prix": 2.5, "quantite": 3}])

    def test_quantite_par_defaut_vaut_1(self):
        panier = ajouter_article("pomme", 2.5)
        self.assertEqual(panier[0]["quantite"], 1)

    def test_deux_appels_sans_panier_renvoient_des_listes_distinctes(self):
        p1 = ajouter_article("pomme", 1)
        p2 = ajouter_article("poire", 2)
        self.assertIsNot(p1, p2)
        self.assertEqual(len(p1), 1)
        self.assertEqual(len(p2), 1)
        self.assertEqual(p1[0]["nom"], "pomme")
        self.assertEqual(p2[0]["nom"], "poire")

    def test_complete_le_panier_passe_en_argument(self):
        panier = [{"nom": "pomme", "prix": 1, "quantite": 1}]
        resultat = ajouter_article("poire", 2, 2, panier)
        self.assertIs(resultat, panier)
        self.assertEqual(len(panier), 2)
        self.assertEqual(panier[1], {"nom": "poire", "prix": 2, "quantite": 2})

    def test_prix_negatif_leve_value_error(self):
        with self.assertRaises(ValueError):
            ajouter_article("pomme", -0.01)

    def test_quantite_zero_leve_value_error(self):
        with self.assertRaises(ValueError):
            ajouter_article("pomme", 1, 0)

    def test_quantite_negative_leve_value_error(self):
        with self.assertRaises(ValueError):
            ajouter_article("pomme", 1, -3)

    def test_prix_zero_accepte(self):
        panier = ajouter_article("cadeau", 0)
        self.assertEqual(panier[0]["prix"], 0)

    def test_quantite_1_acceptee(self):
        panier = ajouter_article("pomme", 1, 1)
        self.assertEqual(panier[0]["quantite"], 1)

    def test_article_au_prix_negatif_n_est_pas_ajoute(self):
        panier = [{"nom": "pomme", "prix": 1, "quantite": 1}]
        with self.assertRaises(ValueError):
            ajouter_article("poire", -5, 1, panier)
        self.assertEqual(panier, [{"nom": "pomme", "prix": 1, "quantite": 1}])

    def test_article_a_quantite_invalide_n_est_pas_ajoute(self):
        panier = []
        with self.assertRaises(ValueError):
            ajouter_article("poire", 5, 0, panier)
        self.assertEqual(panier, [])


class TestTotal(unittest.TestCase):
    def test_compte_tous_les_articles_y_compris_le_dernier(self):
        panier = ajouter_article("a", 10, 1)
        ajouter_article("b", 5, 2, panier)
        self.assertEqual(total(panier), 20)

    def test_panier_vide_vaut_0(self):
        self.assertEqual(total([]), 0)

    def test_un_seul_article(self):
        self.assertEqual(total(ajouter_article("a", 7, 3)), 21)

    def test_plusieurs_articles(self):
        panier = ajouter_article("a", 1, 1)
        ajouter_article("b", 2, 2, panier)
        ajouter_article("c", 3, 3, panier)
        self.assertEqual(total(panier), 14)


class TestAppliquerRemise(unittest.TestCase):
    def test_remise_de_20_pourcent_sur_100(self):
        self.assertEqual(appliquer_remise(100, 20), 80)

    def test_remise_de_0_pourcent_ne_change_rien(self):
        self.assertEqual(appliquer_remise(100, 0), 100)

    def test_remise_de_100_pourcent_donne_0(self):
        self.assertEqual(appliquer_remise(100, 100), 0)

    def test_pourcentage_negatif_leve_value_error(self):
        with self.assertRaises(ValueError):
            appliquer_remise(100, -1)

    def test_pourcentage_superieur_a_100_leve_value_error(self):
        with self.assertRaises(ValueError):
            appliquer_remise(100, 100.01)


class TestPrixMoyen(unittest.TestCase):
    def test_panier_vide_vaut_0(self):
        self.assertEqual(prix_moyen([]), 0)

    def test_moyenne_par_ligne(self):
        # total = 10*1 + 5*2 = 20 ; 2 lignes -> 10 (et non 20/3 par unité)
        panier = ajouter_article("a", 10, 1)
        ajouter_article("b", 5, 2, panier)
        self.assertEqual(prix_moyen(panier), 10)

    def test_un_seul_article_vaut_son_sous_total(self):
        self.assertEqual(prix_moyen(ajouter_article("a", 4, 3)), 12)


class TestCommandeSql(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.execute("CREATE TABLE commandes (id INTEGER, client TEXT)")
        self.conn.executemany(
            "INSERT INTO commandes VALUES (?, ?)",
            [(1, "alice"), (2, "bob"), (3, "o'brien")],
        )

    def tearDown(self):
        self.conn.close()

    def test_renvoie_requete_parametree_et_parametres(self):
        resultat = commande_sql("alice")
        self.assertIsInstance(resultat, tuple)
        self.assertEqual(len(resultat), 2)
        requete, params = resultat
        self.assertIn("?", requete)
        self.assertEqual(params, ("alice",))

    def test_execution_renvoie_les_commandes_du_client(self):
        lignes = self.conn.execute(*commande_sql("alice")).fetchall()
        self.assertEqual(lignes, [(1, "alice")])

    def test_apostrophe_absente_de_la_requete(self):
        requete, params = commande_sql("o'brien")
        self.assertNotIn("o'brien", requete)
        self.assertEqual(params, ("o'brien",))

    def test_apostrophe_executee_sans_erreur(self):
        lignes = self.conn.execute(*commande_sql("o'brien")).fetchall()
        self.assertEqual(lignes, [(3, "o'brien")])

    def test_apostrophe_inconnue_ne_renvoie_rien(self):
        lignes = self.conn.execute(*commande_sql("d'artagnan")).fetchall()
        self.assertEqual(lignes, [])

    def test_injection_absente_de_la_requete(self):
        requete, _ = commande_sql("' OR '1'='1")
        self.assertNotIn("' OR '1'='1", requete)
        self.assertNotIn("OR", requete)

    def test_injection_ne_renvoie_rien(self):
        lignes = self.conn.execute(*commande_sql("' OR '1'='1")).fetchall()
        self.assertEqual(lignes, [])


if __name__ == "__main__":
    unittest.main()
