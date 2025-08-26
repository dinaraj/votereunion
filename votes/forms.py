from django import forms
from .models import Choix


class VoteForm(forms.Form):
    choix = forms.ModelChoiceField(
        label="Votre choix",
        queryset=Choix.objects.none(),
        widget=forms.RadioSelect,
        empty_label=None,
    )

    def __init__(self, *args, **kwargs):
        question = kwargs.pop("question")
        super().__init__(*args, **kwargs)
        self.fields["choix"].queryset = question.choix.all().order_by("id")
