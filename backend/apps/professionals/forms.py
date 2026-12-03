from django import forms

from .models import Professional


class ProfessionalReviewForm(forms.ModelForm):
    reviewed_revision = forms.IntegerField(widget=forms.HiddenInput, required=False)

    class Meta:
        model = Professional
        fields = ("user", "display_name", "crp", "specialty", "approach", "bio",
                  "review_status", "crp_verified_at", "reviewed_revision")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["reviewed_revision"].initial = self.instance.revision

    def clean(self):
        cleaned = super().clean()
        if self.instance.pk:
            # O POST do Django Admin já envolve a validação e o save em transaction.atomic.
            current = Professional.objects.select_for_update().get(pk=self.instance.pk)
            if cleaned.get("reviewed_revision") != current.revision:
                raise forms.ValidationError(
                    "O perfil mudou desde a abertura desta página. Recarregue e revise os dados "
                    "atuais antes de aprovar ou salvar."
                )
        return cleaned
