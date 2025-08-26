from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from .models import Seance, Participant, Question, Choix, Vote
from .forms import VoteForm


@login_required
def seance_landing(request, slug):
    seance = get_object_or_404(Seance, slug=slug, is_active=True)
    participant = Participant.objects.filter(seance=seance, user=request.user).first()
    return render(request, "votes/seance_landing.html", {
        "seance": seance,
        "participant": participant,
    })


@login_required
def seance_entrer(request, slug):
    seance = get_object_or_404(Seance, slug=slug)
    if not seance.is_active:
        messages.warning(request, "Cette séance n'est plus active.")
        return redirect("votes:seance_landing", slug=slug)

    participant, created = Participant.objects.get_or_create(
        seance=seance, user=request.user,
        defaults={"is_present": True},
    )
    if not created and not participant.is_present:
        participant.is_present = True
        participant.save(update_fields=["is_present"])

    messages.success(request, "Vous avez rejoint la séance. Bonne participation !")
    return redirect("votes:seance_home", slug=slug)


@login_required
def seance_home(request, slug):
    seance = get_object_or_404(Seance, slug=slug)
    participant = Participant.objects.filter(seance=seance, user=request.user).first()
    if not participant or not participant.is_present:
        messages.info(request, "Merci d'entrer dans la séance avant de voter.")
        return redirect("votes:seance_landing", slug=slug)

    questions = seance.questions.all().order_by("id")
    # statut de vote de l'utilisateur courant
    votes_par_qid = {v.question_id: v for v in participant.votes.select_related("question", "choix")}
    voted_qids = list(votes_par_qid.keys())

    return render(request, "votes/seance_home.html", {
        "seance": seance,
        "participant": participant,
        "questions": questions,
        "votes_par_qid": votes_par_qid,
        "voted_qids": voted_qids,
    })


@login_required
@transaction.atomic
def question_detail(request, slug, qid):
    seance = get_object_or_404(Seance, slug=slug)
    participant = Participant.objects.filter(seance=seance, user=request.user).first()
    if not participant or not participant.is_present:
        messages.info(request, "Merci d'entrer dans la séance avant de voter.")
        return redirect("votes:seance_landing", slug=slug)

    question = get_object_or_404(Question, id=qid, seance=seance)

    if not seance.is_active:
        messages.warning(request, "Séance inactive.")
        return redirect("votes:seance_home", slug=slug)

    if not question.is_active:
        messages.warning(request, "Cette question n'est pas ouverte aux votes.")
        return redirect("votes:seance_home", slug=slug)

    # déjà voté ?
    if Vote.objects.filter(participant=participant, question=question).exists():
        messages.info(request, "Vous avez déjà voté pour cette question.")
        return redirect("votes:seance_home", slug=slug)

    if request.method == "POST":
        form = VoteForm(request.POST, question=question)
        if form.is_valid():
            choix = form.cleaned_data["choix"]
            # stocke en session pour confirmation
            request.session["vote_pending"] = {
                "seance": seance.slug,
                "question": question.id,
                "choix": choix.id,
            }
            return redirect("votes:vote_confirmer", slug=slug, qid=question.id)
    else:
        form = VoteForm(question=question)

    return render(request, "votes/question_detail.html", {
        "seance": seance,
        "participant": participant,
        "question": question,
        "form": form,
    })


@login_required
def vote_confirmer(request, slug, qid):
    seance = get_object_or_404(Seance, slug=slug)

    participant = Participant.objects.filter(seance=seance, user=request.user).first()
    if not participant or not participant.is_present:
        return redirect("votes:seance_landing", slug=slug)

    pending = request.session.get("vote_pending")
    if not pending or pending.get("seance") != seance.slug or pending.get("question") != qid:
        messages.error(request, "Aucun vote en attente.")
        return redirect("votes:seance_home", slug=slug)

    question = get_object_or_404(Question, id=qid, seance=seance)
    choix = get_object_or_404(Choix, id=pending.get("choix"), question=question)

    return render(request, "votes/vote_confirmer.html", {
        "seance": seance,
        "participant": participant,
        "question": question,
        "choix": choix,
    })


@login_required
@transaction.atomic
def vote_soumettre(request, slug, qid):
    seance = get_object_or_404(Seance, slug=slug)

    participant = Participant.objects.filter(seance=seance, user=request.user).first()
    if not participant or not participant.is_present:
        return redirect("votes:seance_landing", slug=slug)

    pending = request.session.pop("vote_pending", None)
    if not pending or pending.get("seance") != seance.slug or pending.get("question") != qid:
        messages.error(request, "Aucun vote à soumettre.")
        return redirect("votes:seance_home", slug=slug)

    question = get_object_or_404(Question, id=qid, seance=seance)
    if not seance.is_active or not question.is_active:
        messages.warning(request, "La question n'accepte plus de votes.")
        return redirect("votes:seance_home", slug=slug)

    choix = get_object_or_404(Choix, id=pending.get("choix"), question=question)

    Vote.objects.get_or_create(participant=participant, question=question, defaults={"choix": choix})
    messages.success(request, "Votre vote a été enregistré.")
    return redirect("votes:seance_home", slug=slug)


@login_required
def seance_resultats(request, slug):
    seance = get_object_or_404(Seance, slug=slug)

    questions = seance.questions.all().order_by("id")

    blocks = []
    for q in questions:
        total = q.votes.count()
        lignes = []
        for c in q.choix.all():
            n = c.votes.count()
            lignes.append({
                "libelle": c.name,
                "count": n,
                "pct": round((n / total) * 100, 1) if total else 0,
            })
        blocks.append({"q": q, "rows": lignes, "total": total})

    return render(request, "votes/seance_resultats.html", {
        "seance": seance,
        "blocks": blocks,
    })
