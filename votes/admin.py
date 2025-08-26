# votes/admin.py
from django.contrib import admin
from django.db.models import Count, Q
from .models import Seance, Participant, Question, Choix, Vote


class ChoixInline(admin.TabularInline):
    model = Choix
    extra = 1
    fields = ("name", "votes_count_display")
    readonly_fields = ("votes_count_display",)

    @admin.display(description="Votes")
    def votes_count_display(self, obj):
        return obj.votes.count()


# ========= Actions =========
@admin.action(description="Activer les séances sélectionnées")
def activer_seances(modeladmin, request, queryset):
    queryset.update(is_active=True)


@admin.action(description="Désactiver les séances sélectionnées")
def desactiver_seances(modeladmin, request, queryset):
    queryset.update(is_active=False)


@admin.action(description="Publier les questions sélectionnées")
def publier_questions(modeladmin, request, queryset):
    queryset.update(publie=True, cloture=False)


@admin.action(description="Clôturer les questions sélectionnées")
def cloturer_questions(modeladmin, request, queryset):
    queryset.update(cloture=True)


@admin.action(description="Réinitialiser (dépublier) les questions sélectionnées")
def reinitialiser_questions(modeladmin, request, queryset):
    queryset.update(publie=False, cloture=False)


@admin.register(Seance)
class SeanceAdmin(admin.ModelAdmin):
    list_display = (
        "id", "name", "slug", "is_active",
        "participants_count_display",
        "questions_count_display",
        "active_questions_count_display",
        "total_votes_count_display",
        "date_heure", "created_at",
    )
    list_filter = ("is_active", "created_at", "date_heure")
    search_fields = ("name", "slug", "description")
    readonly_fields = ("slug", "created_at", "updated_at")
    actions = [activer_seances, desactiver_seances]
    ordering = ("-created_at", "id")

    fieldsets = (
        (None, {
            "fields": ("name", "slug", "is_active", "date_heure", "description")
        }),
        ("Métadonnées", {
            "classes": ("collapse",),
            "fields": ("created_at", "updated_at")
        })
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            _participants=Count("participants", distinct=True),
            _questions=Count("questions", distinct=True),
            _active_questions=Count(
                "questions",
                filter=Q(questions__publie=True, questions__cloture=False),
                distinct=True,
            ),
            _votes=Count("questions__votes", distinct=True),
        )

    @admin.display(description="Participants")
    def participants_count_display(self, obj):
        return getattr(obj, "_participants", obj.participants_count)

    @admin.display(description="Questions")
    def questions_count_display(self, obj):
        return getattr(obj, "_questions", obj.questions_count)

    @admin.display(description="Questions actives")
    def active_questions_count_display(self, obj):
        return getattr(obj, "_active_questions", obj.active_questions_count)

    @admin.display(description="Votes (total)")
    def total_votes_count_display(self, obj):
        # annotation prioritaire (évite N requêtes)
        return getattr(obj, "_votes", obj.total_votes_count)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = (
        "id", "seance", "short_content",
        "publie", "cloture", "is_active_display",
        "votes_count_display", "participation_rate_display",
    )
    list_filter = ("seance", "publie", "cloture")
    search_fields = ("content", "seance__name", "seance__slug")
    actions = [publier_questions, cloturer_questions, reinitialiser_questions]
    inlines = [ChoixInline]
    ordering = ("id",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(_votes=Count("votes", distinct=True))

    @admin.display(description="Énoncé")
    def short_content(self, obj):
        return (obj.content or "")[:60]

    @admin.display(boolean=True, description="Active")
    def is_active_display(self, obj):
        return obj.is_active

    @admin.display(description="Votes")
    def votes_count_display(self, obj):
        return getattr(obj, "_votes", obj.votes_count)

    @admin.display(description="Participation (%)")
    def participation_rate_display(self, obj):
        return obj.participation_rate


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = ("id", "seance", "user_display", "is_present", "created_at")
    list_filter = ("seance", "is_present", "created_at")
    search_fields = (
        "user__email", "user__first_name", "user__last_name",
        "seance__name", "seance__slug"
    )
    autocomplete_fields = ("seance", "user")
    ordering = ("-created_at", "id")

    @admin.display(description="Utilisateur")
    def user_display(self, obj):
        # email > nom complet > str(user)
        return getattr(obj.user, "email", None) or obj.user.get_full_name() or str(obj.user)


@admin.register(Vote)
class VoteAdmin(admin.ModelAdmin):
    list_display = ("id", "seance_display", "question_display", "participant_display", "choix", "created_at")
    list_filter = ("question__seance", "question", "choix")
    search_fields = (
        "participant__user__email",
        "participant__user__first_name",
        "participant__user__last_name",
        "question__content",
        "choix__name",
        "question__seance__name",
        "question__seance__slug",
    )
    autocomplete_fields = ("participant", "question", "choix")
    ordering = ("id",)

    @admin.display(description="Séance")
    def seance_display(self, obj):
        return obj.question.seance

    @admin.display(description="Question")
    def question_display(self, obj):
        return f"Q{obj.question_id} – {(obj.question.content or '')[:40]}"

    @admin.display(description="Participant")
    def participant_display(self, obj):
        u = obj.participant.user
        return getattr(u, "email", None) or u.get_full_name() or str(u)


@admin.register(Choix)
class ChoixAdmin(admin.ModelAdmin):
    list_display = ("id", "question", "name", "votes_count_display")
    list_filter = ("question__seance", "question")
    search_fields = (
        "name",
        "question__content",
        "question__seance__name",
        "question__seance__slug",
    )
    ordering = ("question", "id")

    @admin.display(description="Votes")
    def votes_count_display(self, obj):
        return obj.votes.count()
