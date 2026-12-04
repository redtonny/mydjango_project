"""Tests de non-regression des correctifs de l'application blog.

Lancer :
    python manage.py test blog --settings=monsite.settings_test -v 2
"""
import re
from datetime import datetime, timezone as dt_timezone
from urllib.parse import quote

from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import resolve, reverse
from django.utils import timezone
from django.utils.html import escape

from . import views
from .models import TutorialCategory, TutorialSeries, Tutoriales

# URL publiques attendues (avec barre finale), ecrites en dur volontairement :
# ce sont elles que les utilisateurs et la barre de navigation emploient.
URL_LOGIN = "/login/"
URL_REGISTER = "/register/"
URL_LOGOUT = "/logout/"


def utc(*args):
    return datetime(*args, tzinfo=dt_timezone.utc)


def creer_categorie(slug="langages-bas-niveau-58", nom="Langages bas niveau"):
    return TutorialCategory.objects.create(
        tutorial_category=nom,
        category_summary="Resume de la categorie " + nom,
        category_slug=slug,
    )


def creer_serie(categorie, nom, resume="Resume de serie"):
    return TutorialSeries.objects.create(
        tutorial_series=nom,
        tutorial_category=categorie,
        series_summary=resume,
    )


def creer_tutoriel(serie, slug, titre, publie):
    return Tutoriales.objects.create(
        tutoriales_title=titre,
        tutoriales_content="<p>Contenu de " + titre + "</p>",
        tutoriales_published=publie,
        tutorial_series=serie,
        tutoriales_slug=slug,
    )


def textes_messages(response):
    return [str(m) for m in response.context["messages"]]


# ---------------------------------------------------------------------------
# 1. Slug inconnu
# ---------------------------------------------------------------------------
class SlugInconnuTests(TestCase):
    def test_slug_inconnu_renvoie_404(self):
        creer_categorie()
        response = self.client.get("/slug-qui-nexiste-pas-7319")
        self.assertEqual(response.status_code, 404)

    def test_charge_xss_dans_l_url_n_est_pas_refletee(self):
        # Le convertisseur <single_slug> refuse "/", donc "<script>...</script>"
        # est rejete par le resolveur d'URL avant la vue ; on teste aussi une
        # charge sans "/" qui, elle, atteint bien la vue single_slug.
        charges = [
            "<svg onload=alert(4091)>",
            "<script>alert(1)</script>",
        ]
        for charge in charges:
            with self.subTest(charge=charge):
                response = self.client.get("/" + quote(charge))
                self.assertNotIn(charge, response.content.decode())
                self.assertEqual(response.status_code, 404)


# ---------------------------------------------------------------------------
# 2. Categorie contenant une serie vide
# ---------------------------------------------------------------------------
class CategorieSerieVideTests(TestCase):
    def setUp(self):
        self.categorie = creer_categorie(slug="systemes-embarques-23", nom="Systemes embarques")
        self.serie_vide = creer_serie(self.categorie, "Serie fantome 64")
        self.serie_pleine = creer_serie(self.categorie, "Serie remplie 17")
        self.tuto = creer_tutoriel(self.serie_pleine, "registres-gpio-17", "Registres GPIO",
                                   utc(2026, 4, 9, 13, 47, 21))

    def test_page_categorie_avec_serie_vide_renvoie_200(self):
        response = self.client.get("/systemes-embarques-23")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "blog/category.html")

    def test_serie_vide_absente_et_serie_pleine_presente(self):
        response = self.client.get("/systemes-embarques-23")
        self.assertNotIn(self.serie_vide, response.context["part_one"])
        self.assertEqual(response.context["part_one"], {self.serie_pleine: "registres-gpio-17"})
        self.assertNotContains(response, "Serie fantome 64")
        self.assertContains(response, 'href="registres-gpio-17"')


# ---------------------------------------------------------------------------
# 3. Unicite des slugs
# ---------------------------------------------------------------------------
class UniciteTests(TestCase):
    def test_deux_tutoriels_avec_le_meme_slug_leve_integrity_error(self):
        serie = creer_serie(creer_categorie(), "Pointeurs 31")
        creer_tutoriel(serie, "arithmetique-pointeurs-31", "Premier", utc(2026, 1, 3, 8, 14, 5))
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                creer_tutoriel(serie, "arithmetique-pointeurs-31", "Doublon", utc(2026, 1, 4, 8, 14, 5))

    def test_deux_categories_avec_le_meme_slug_leve_integrity_error(self):
        creer_categorie(slug="reseaux-bas-niveau-46", nom="Reseaux A")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                creer_categorie(slug="reseaux-bas-niveau-46", nom="Reseaux B")


# ---------------------------------------------------------------------------
# 4. Deconnexion
# ---------------------------------------------------------------------------
class DeconnexionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lothaire_5208", "lothaire@exemple.fr", "Vb7#kLq2!mXr")

    def _connecte(self, client):
        return str(client.session.get(SESSION_KEY)) == str(self.user.pk)

    def test_get_logout_renvoie_405_et_garde_l_utilisateur_connecte(self):
        self.client.force_login(self.user)
        response = self.client.get(URL_LOGOUT)
        self.assertEqual(response.status_code, 405)
        self.assertTrue(self._connecte(self.client))

    def test_post_logout_avec_jeton_csrf_du_formulaire_deconnecte(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        page = client.get(reverse("blog:index"))
        # Jeton pris dans le formulaire de deconnexion de la barre de navigation.
        trouve = re.search(
            r'action="/logout/".*?name="csrfmiddlewaretoken" value="([^"]+)"',
            page.content.decode(),
            re.DOTALL,
        )
        self.assertIsNotNone(trouve, "formulaire POST de deconnexion avec jeton CSRF introuvable")
        response = client.post(URL_LOGOUT, {"csrfmiddlewaretoken": trouve.group(1)})
        self.assertRedirects(response, reverse("blog:index"), fetch_redirect_response=False)
        self.assertFalse(self._connecte(client))
        self.assertNotIn(SESSION_KEY, client.session)

    def test_post_logout_sans_jeton_csrf_renvoie_403(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        client.get(reverse("blog:index"))  # pose le cookie csrftoken
        response = client.post(URL_LOGOUT, {})
        self.assertEqual(response.status_code, 403)
        self.assertTrue(self._connecte(client))


# ---------------------------------------------------------------------------
# 5. Routes et barre de navigation
# ---------------------------------------------------------------------------
class RoutesTests(TestCase):
    def test_routes_resolvent_vers_les_bonnes_vues(self):
        attendus = [
            ("blog:login", URL_LOGIN, views.login_view),
            ("blog:register", URL_REGISTER, views.register),
            ("blog:logout", URL_LOGOUT, views.logout_view),
        ]
        for nom, url, vue in attendus:
            with self.subTest(nom=nom):
                self.assertEqual(reverse(nom), url)
                self.assertEqual(resolve(url).func, vue)
                self.assertEqual(resolve(url).view_name, nom)

    def test_navbar_anonyme_sans_liens_sans_barre_finale(self):
        response = self.client.get(reverse("blog:index"))
        contenu = response.content.decode()
        self.assertNotIn('href="/login"', contenu)
        self.assertNotIn('href="/register"', contenu)
        self.assertIn('href="/login/"', contenu)
        self.assertIn('href="/register/"', contenu)

    def test_navbar_connecte_sans_lien_account_ni_logout_en_get(self):
        user = User.objects.create_user("isaure_9137", "isaure@exemple.fr", "Hn4$tRw8!cZp")
        self.client.force_login(user)
        response = self.client.get(reverse("blog:index"))
        contenu = response.content.decode()
        self.assertNotIn('href="/account', contenu)
        self.assertNotIn('href="/logout', contenu)
        self.assertRegex(contenu, r'<form method="post" action="/logout/"')
        self.assertIn("isaure_9137", contenu)


# ---------------------------------------------------------------------------
# 6. Inscription
# ---------------------------------------------------------------------------
class InscriptionTests(TestCase):
    MDP = "Zq8!vRt2#pLm"

    def _donnees(self, **surcharges):
        donnees = {
            "username": "ondine_7319",
            "email": "ondine.7319@exemple.fr",
            "password1": self.MDP,
            "password2": self.MDP,
        }
        donnees.update(surcharges)
        return donnees

    def _verifie_formulaire_lie_avec_erreur(self, response, champ):
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertTrue(form.is_bound)
        self.assertEqual(form["username"].value(), "ondine_7319")
        self.assertContains(response, 'value="ondine_7319"')
        self.assertIn(champ, form.errors)
        erreur = form.errors[champ][0]
        self.assertIn(f"{champ}: {erreur}", textes_messages(response))
        self.assertContains(response, escape(erreur))
        self.assertFalse(User.objects.filter(username="ondine_7319").exists())

    def test_mots_de_passe_differents_renvoie_formulaire_lie_avec_erreur(self):
        response = self.client.post(URL_REGISTER, self._donnees(password2="Zq8!vRt2#pLx"))
        self._verifie_formulaire_lie_avec_erreur(response, "password2")

    def test_email_invalide_renvoie_formulaire_lie_avec_erreur(self):
        response = self.client.post(URL_REGISTER, self._donnees(email="ondine_7319-at-exemple.fr"))
        self._verifie_formulaire_lie_avec_erreur(response, "email")

    def test_inscription_valide_cree_l_utilisateur_et_redirige(self):
        response = self.client.post(URL_REGISTER, self._donnees())
        self.assertRedirects(response, reverse("blog:index"))
        user = User.objects.get(username="ondine_7319")
        self.assertEqual(user.email, "ondine.7319@exemple.fr")
        self.assertTrue(user.check_password(self.MDP))
        self.assertEqual(str(self.client.session.get(SESSION_KEY)), str(user.pk))


# ---------------------------------------------------------------------------
# 7. Connexion
# ---------------------------------------------------------------------------
class ConnexionTests(TestCase):
    MDP = "Kp3$wQz9!nTe"

    def setUp(self):
        self.user = User.objects.create_user("maelis_4826", "maelis@exemple.fr", self.MDP)

    def test_mauvais_mot_de_passe_renvoie_formulaire_lie_sans_connexion(self):
        response = self.client.post(URL_LOGIN, {"username": "maelis_4826", "password": "Kp3$wQz9!nTf"})
        self.assertEqual(response.status_code, 200)
        form = response.context["form"]
        self.assertTrue(form.is_bound)
        self.assertEqual(form["username"].value(), "maelis_4826")
        self.assertContains(response, 'value="maelis_4826"')
        self.assertNotIn(SESSION_KEY, self.client.session)
        self.assertIn("Invalid username or password", textes_messages(response))

    def test_bon_mot_de_passe_connecte_avec_message_sans_created(self):
        response = self.client.post(URL_LOGIN, {"username": "maelis_4826", "password": self.MDP},
                                    follow=True)
        self.assertEqual(response.redirect_chain, [(reverse("blog:index"), 302)])
        self.assertEqual(str(self.client.session.get(SESSION_KEY)), str(self.user.pk))
        messages = textes_messages(response)
        self.assertTrue(any("maelis_4826" in m for m in messages), messages)
        self.assertFalse(any("created" in m.lower() for m in messages), messages)

    def test_page_de_connexion_a_un_bouton_login(self):
        response = self.client.get(URL_LOGIN)
        self.assertEqual(response.status_code, 200)
        self.assertInHTML('<button type="submit" class="btn">Login</button>', response.content.decode())
        self.assertNotContains(response, ">Register</button>")


# ---------------------------------------------------------------------------
# 8. Series homonymes dans une meme categorie
# ---------------------------------------------------------------------------
class SeriesHomonymesTests(TestCase):
    def setUp(self):
        self.categorie = creer_categorie(slug="programmation-rust-58", nom="Programmation Rust")
        self.serie_a = creer_serie(self.categorie, "Les bases", "Serie A")
        self.serie_b = creer_serie(self.categorie, "Les bases", "Serie B")
        # B1 est le tutoriel le plus ancien de toute la categorie : l'ancien code
        # (filtre sur le NOM de serie) le prenait comme premier tutoriel de A aussi.
        self.b1 = creer_tutoriel(self.serie_b, "emprunts-b1-82", "Emprunts B1", utc(2026, 2, 7, 6, 3, 41))
        self.a1 = creer_tutoriel(self.serie_a, "ownership-a1-37", "Ownership A1", utc(2026, 3, 14, 9, 26, 53))
        self.a2 = creer_tutoriel(self.serie_a, "lifetimes-a2-37", "Lifetimes A2", utc(2026, 5, 2, 17, 8, 12))
        self.b2 = creer_tutoriel(self.serie_b, "traits-b2-82", "Traits B2", utc(2026, 6, 11, 22, 49, 30))

    def test_barre_laterale_ne_montre_que_la_serie_du_tutoriel(self):
        response = self.client.get("/ownership-a1-37")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["sidebar"]), [self.a1, self.a2])
        self.assertEqual(response.context["this_tutorial_idx"], 0)
        self.assertNotContains(response, "Emprunts B1")
        self.assertNotContains(response, "Traits B2")

    def test_index_du_tutoriel_courant_dans_sa_propre_serie(self):
        response = self.client.get("/traits-b2-82")
        self.assertEqual(list(response.context["sidebar"]), [self.b1, self.b2])
        self.assertEqual(response.context["this_tutorial_idx"], 1)

    def test_page_categorie_pointe_chaque_serie_vers_son_premier_tutoriel(self):
        response = self.client.get("/programmation-rust-58")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["part_one"],
            {self.serie_a: "ownership-a1-37", self.serie_b: "emprunts-b1-82"},
        )
        self.assertContains(response, 'href="ownership-a1-37"', count=1)
        self.assertContains(response, 'href="emprunts-b1-82"', count=1)


# ---------------------------------------------------------------------------
# 9. Modele
# ---------------------------------------------------------------------------
class ModeleTests(TestCase):
    def test_date_de_publication_par_defaut_avec_fuseau(self):
        champ = Tutoriales._meta.get_field("tutoriales_published")
        self.assertTrue(timezone.is_aware(champ.get_default()))

    def test_tutoriel_cree_sans_date_recoit_une_date_avec_fuseau(self):
        serie = creer_serie(creer_categorie(), "Concurrence 29")
        tuto = Tutoriales.objects.create(
            tutoriales_title="Mutex 29", tutoriales_content="x",
            tutorial_series=serie, tutoriales_slug="mutex-29",
        )
        self.assertTrue(timezone.is_aware(tuto.tutoriales_published))

    def test_les_foreign_key_n_ont_pas_de_valeur_par_defaut(self):
        champs = [
            TutorialSeries._meta.get_field("tutorial_category"),
            Tutoriales._meta.get_field("tutorial_series"),
        ]
        for champ in champs:
            with self.subTest(champ=champ.name):
                self.assertFalse(champ.has_default())
