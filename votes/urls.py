from django.urls import path
from . import views


urlpatterns = [
    # Page d'accueil d'une séance (via slug) + entrée/présence
    path("s/<slug:slug>/", views.seance_landing, name="seance_landing"),
    path("s/<slug:slug>/entrer/", views.seance_entrer, name="seance_entrer"),

    # Espace de vote et questions
    path("s/<slug:slug>/home/", views.seance_home, name="seance_home"),
    path("s/<slug:slug>/q/<int:qid>/", views.question_detail, name="question_detail"),
    path("s/<slug:slug>/q/<int:qid>/confirmer/", views.vote_confirmer, name="vote_confirmer"),
    path("s/<slug:slug>/q/<int:qid>/soumettre/", views.vote_soumettre, name="vote_soumettre"),

    # Résultats (projetables)
    path("s/<slug:slug>/resultats/", views.seance_resultats, name="seance_resultats"),
]