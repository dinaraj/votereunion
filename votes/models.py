from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.crypto import get_random_string


User = get_user_model()


class Seance(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True, editable=False)
    date_heure = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True, help_text="Séance ouverte aux votes")
    description = models.TextField(blank=True, help_text="Description de la séance")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "séance"
        verbose_name_plural = "séances"
        ordering = ["-created_at", "id"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            # Amélioration: slugs plus lisibles
            base_slug = self.name[:20].lower().replace(' ', '-') if len(self.name) < 20 else ""
            for i in range(10):  # Plus d'essais
                if base_slug and i == 0:
                    candidate = f"{base_slug}-{get_random_string(4).lower()}"
                else:
                    candidate = get_random_string(8).lower()

                if not Seance.objects.filter(slug=candidate).exists():
                    self.slug = candidate
                    break
        return super().save(*args, **kwargs)

    # Propriétés utiles
    @property
    def participants_count(self):
        return self.participants.count()

    @property
    def questions_count(self):
        return self.questions.count()

    @property
    def active_questions_count(self):
        return self.questions.filter(publie=True, cloture=False).count()

    @property
    def total_votes_count(self):
        return Vote.objects.filter(question__seance=self).count()


class Participant(models.Model):
    seance = models.ForeignKey(Seance, on_delete=models.CASCADE, related_name='participants')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='participations')
    created_at = models.DateTimeField(auto_now_add=True)
    is_present = models.BooleanField(default=True, help_text="Présent à la séance")

    class Meta:
        unique_together = (('user', 'seance'),)
        verbose_name = "participant"
        verbose_name_plural = "participants"
        ordering = ["created_at", "id"]

    def __str__(self):
        return f'{self.user} @ {self.seance}'


class Question(models.Model):
    seance = models.ForeignKey(Seance, on_delete=models.CASCADE, related_name='questions')
    content = models.TextField()
    publie = models.BooleanField(default=False)
    cloture = models.BooleanField(default=False)

    class Meta:
        verbose_name = "question"
        verbose_name_plural = "questions"
        ordering = ["id"]

    def __str__(self):
        return f"Q{self.id}. {self.content[:40]}..."

    @property
    def is_active(self) -> bool:
        return self.publie and not self.cloture

    @property
    def votes_count(self):
        return self.votes.count()

    @property
    def participation_rate(self):
        """Taux de participation en %"""
        total_participants = self.seance.participants.filter(is_present=True).count()
        if total_participants == 0:
            return 0
        return round((self.votes_count / total_participants) * 100, 1)

    def get_results(self):
        """Résultats détaillés de la question"""
        results = {}
        for choix in self.choix.all():
            votes_count = choix.votes.count()
            results[choix.name] = {
                'count': votes_count,
                'percentage': round((votes_count / self.votes_count * 100), 1) if self.votes_count > 0 else 0
            }
        return results


class Choix(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choix')
    name = models.CharField(max_length=100)

    class Meta:
        verbose_name = 'choix'
        verbose_name_plural = 'choix'

    def __str__(self):
        return f"[Q{self.question_id}] {self.name}"

    @property
    def votes_count(self):
        return self.votes.count()


class Vote(models.Model):
    participant = models.ForeignKey(Participant, on_delete=models.CASCADE, related_name='votes')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='votes')
    choix = models.ForeignKey(Choix, on_delete=models.PROTECT, related_name='votes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = (('participant', 'question'),)
        verbose_name = "vote"
        verbose_name_plural = "votes"
        ordering = ["id"]

    def __str__(self):
        return f"{self.participant} {self.question} : {self.choix}"

    def clean(self):
        # Validation existante
        if self.choix and self.question and self.choix.question_id != self.question_id:
            raise ValidationError("Le choix sélectionné n'appartient pas à cette question.")

        # Validations supplémentaires
        if not self.question.is_active:
            raise ValidationError("Cette question n'accepte plus de votes.")

        if not self.question.seance.is_active:
            raise ValidationError("Cette séance n'est plus active.")

        if not self.participant.is_present:
            raise ValidationError("Seuls les participants présents peuvent voter.")
