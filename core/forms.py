from django import forms
from django.utils import timezone
from curriculum.models import CurriculumProposal
from opportunities.models import Opportunity
from skills.models import Skill
from challenges.models import LiveChallenge
from applications.models import InterviewSlot
from accounts.models import Company


class OpportunityForm(forms.ModelForm):
    required_skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.order_by("name"),
        required=False,
        widget=forms.SelectMultiple(attrs={"size": 6}),
    )

    class Meta:
        model = Opportunity
        fields = (
            "title", "opportunity_type", "description", "stipend", "ctc",
            "deadline", "cgpa_minimum", "departments", "location", "positions",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "deadline": forms.DateInput(attrs={"type": "date"}),
            "departments": forms.SelectMultiple(attrs={"size": 4}),
            "stipend": forms.NumberInput(attrs={"min": 0}),
            "ctc": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "cgpa_minimum": forms.NumberInput(attrs={"min": 0, "max": 10, "step": "0.01"}),
            "positions": forms.NumberInput(attrs={"min": 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["required_skills"].initial = self.instance.opportunity_skills.values_list("skill_id", flat=True)

    def clean_deadline(self):
        deadline = self.cleaned_data["deadline"]
        if deadline < timezone.localdate():
            raise forms.ValidationError("The application deadline cannot be in the past.")
        return deadline


class CompanyProfileForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ("website", "industry", "description", "address")
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}


class InterviewScheduleForm(forms.ModelForm):
    class Meta:
        model = InterviewSlot
        fields = ("scheduled_at", "mode", "location")
        widgets = {"scheduled_at": forms.DateTimeInput(attrs={"type": "datetime-local"})}

    def clean_scheduled_at(self):
        scheduled_at = self.cleaned_data["scheduled_at"]
        if scheduled_at <= timezone.now():
            raise forms.ValidationError("Choose a future interview time.")
        return scheduled_at


class ChallengeForm(forms.ModelForm):
    class Meta:
        model = LiveChallenge
        fields = ("title", "description", "skills", "deadline")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "skills": forms.SelectMultiple(attrs={"size": 5}),
            "deadline": forms.DateInput(attrs={"type": "date"}),
        }

    def clean_deadline(self):
        deadline = self.cleaned_data["deadline"]
        if deadline < timezone.localdate():
            raise forms.ValidationError("The challenge deadline cannot be in the past.")
        return deadline


class SubmissionGradeForm(forms.Form):
    score = forms.IntegerField(min_value=0, max_value=100)


class CurriculumProposalForm(forms.ModelForm):
    class Meta:
        model = CurriculumProposal
        fields = ("title", "course", "rationale", "proposed_skills")
        widgets = {
            "rationale": forms.Textarea(attrs={"rows": 4}),
            "proposed_skills": forms.SelectMultiple(attrs={"size": 5}),
        }
