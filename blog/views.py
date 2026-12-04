from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import Tutoriales, TutorialCategory, TutorialSeries
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import login, logout
from django.contrib import messages
from .forms import NewUserForm


def single_slug( request, single_slug):
    """Affiche une catégorie ou un tutoriel selon le slug de l'URL (/<slug>).

    - Slug de catégorie : rend blog/category.html avec, pour chaque série
      de la catégorie, le slug de son premier tutoriel publié. Les séries
      sans tutoriel sont ignorées.
    - Slug de tutoriel : rend blog/tutorial.html avec le tutoriel et les
      autres tutoriels de sa série (barre latérale).
    - Slug inconnu : lève Http404.

    Pas de restriction de méthode HTTP.
    """
    categories= [ c.category_slug for c in TutorialCategory.objects.all()]
    if single_slug in categories:
        matching_series= TutorialSeries.objects.filter(tutorial_category__category_slug= single_slug)
        
        series_url= {}
        for m in matching_series.all():
            part_one= Tutoriales.objects.filter(tutorial_series=m).order_by("tutoriales_published").first()
            if part_one is None:
                continue
            series_url[m]= part_one.tutoriales_slug
        return render(request,
                      "blog/category.html",
                      {"part_one": series_url})
    
    # Slug inconnu -> Http404 (ne jamais renvoyer le slug brut dans la reponse HTML).
    this_tutorial= get_object_or_404(Tutoriales, tutoriales_slug= single_slug)
    tutorials_from_series= Tutoriales.objects.filter(tutorial_series= this_tutorial.tutorial_series).order_by("tutoriales_published")

    this_tutorial_idx= list(tutorials_from_series).index(this_tutorial)
    return render(request,
                  "blog/tutorial.html",
                  {"tutorial": this_tutorial,
                   "sidebar": tutorials_from_series,
                   "this_tutorial_idx": this_tutorial_idx})

def index(request):
    return render(request=request,
                  template_name="blog/categories.html",
                  context={"categories": TutorialCategory.objects.all})

def register(request):
   """Inscription d'un utilisateur (/register/).

   - GET (ou toute méthode autre que POST) : affiche un formulaire vide.
   - POST valide : crée le compte, connecte l'utilisateur et redirige
     vers blog:index.
   - POST invalide : ajoute un message d'erreur par champ et réaffiche
     le formulaire rempli (statut 200).
   """
   if request.method == "POST":
       form=NewUserForm(request.POST)
       if form.is_valid():
           user = form.save()
           username= form.cleaned_data.get('username')
           messages.success(request, f"New account created: {username}")
           login(request, user)
           messages.info(request, f"You are now logged is a: {username}")
           return redirect('blog:index')
       else:
           for field, errors in form.errors.items():
               for error in errors:
                   messages.error(request, f"{field}: {error}")
   else:
       form = NewUserForm()

   return render (request,
                   "blog/register.html",
                   context={"form": form})
   
@require_POST
def logout_view(request):
    """Déconnecte l'utilisateur (/logout/) et redirige vers blog:index.

    POST uniquement (formulaire de la barre de navigation, avec jeton
    CSRF) : toute autre méthode renvoie 405, sans déconnecter.
    """
    logout(request)
    messages.info(request, "You are logged out succesfully!")
    return redirect('blog:index')

def login_view(request):
    """Connexion d'un utilisateur (/login/).

    - GET (ou toute méthode autre que POST) : affiche le formulaire.
    - POST valide : connecte l'utilisateur et redirige vers blog:index.
    - POST invalide : message « Invalid username or password » et
      réaffichage du formulaire (statut 200).
    """
    if request.method== "POST":
        form=AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.info(request, f"You are now logged in as: {user.username}")
            return redirect('blog:index')
        else:
            messages.error(request, "Invalid username or password")
    else:
        form = AuthenticationForm(request)
    return render(request,
                  "blog/login.html",
                  {"form": form})