from django import forms
from django.utils import timezone

from .models import Professional


class ProfessionalReviewForm(forms.ModelForm):
    reason = forms.CharField(label='Justificativa administrativa', required=False, max_length=500,
                             help_text='Obrigatória para decisões. Não inclua dados clínicos.')
    reviewed_revision = forms.IntegerField(widget=forms.HiddenInput, required=False)

    class Meta:
        model = Professional
        fields = ("user", "display_name", "crp", "specialty", "approach", "bio",
                  "review_status", "crp_verified_at", "reviewed_revision", "reason")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["reviewed_revision"].initial = self.instance.revision

    def clean(self):
        cleaned = super().clean()
        reviewed = cleaned.get('crp_verified_at')
        if reviewed and reviewed > timezone.now():
            self.add_error('crp_verified_at', 'A data da conferência não pode ser futura.')
        if cleaned.get('review_status') == 'approved':
            user = cleaned.get('user')
            if user and (not user.is_active or user.role != 'professional'):
                self.add_error('user', 'A aprovação exige uma conta profissional ativa.')
        if self.instance.pk:
            # O POST do Django Admin já envolve a validação e o save em transaction.atomic.
            current = Professional.objects.select_for_update().get(pk=self.instance.pk)
            if cleaned.get("reviewed_revision") != current.revision:
                raise forms.ValidationError(
                    "O perfil mudou desde a abertura desta página. Recarregue e revise os dados "
                    "atuais antes de aprovar ou salvar."
                )
            if current.user_id != getattr(cleaned.get('user'), 'pk', None):
                self.add_error('user', 'Não é permitido transferir um perfil entre contas.')
        if (self.instance.pk or cleaned.get('review_status') != 'pending' or reviewed):
            if not cleaned.get('reason'):
                self.add_error('reason', 'Informe o motivo da revisão.')
        return cleaned
