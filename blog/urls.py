from django.urls import path
from . import views


app_name='blog'
urlpatterns = [
    path('', views.index, name='index'),
    path('register/', views.register, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('login/', views.login_view, name='login'),
    path("<single_slug>", views.single_slug, name="single_slug"),
]
