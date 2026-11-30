from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import User, Department, StudentProfile, Company
from skills.models import StudentSkill
from internships.models import WeeklyLog
from challenges.models import ChallengeSubmission


class LoginForm(AuthenticationForm):
    username = forms.CharField(label="Email or username", widget=forms.TextInput(attrs={"placeholder": "student@skillsetu.edu"}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"placeholder": "Enter your password"}))

    def clean(self):
        identifier = self.cleaned_data.get("username", "").strip()
        if "@" in identifier:
            matching_usernames = User.objects.filter(email__iexact=identifier, is_active=True).values_list("username", flat=True)
            if matching_usernames.count() == 1:
                self.cleaned_data["username"] = matching_usernames.first()
        return super().clean()


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    role = forms.ChoiceField(
        choices=(("Student", "Student"), ("Faculty", "Faculty"), ("Recruiter", "Recruiter")),
        widget=forms.RadioSelect,
        initial="Student",
    )
    phone = forms.CharField(max_length=20, required=False)
    department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False)
    faculty_department = forms.ModelChoiceField(queryset=Department.objects.all(), required=False)
    roll_number = forms.CharField(max_length=30, required=False)
    cgpa = forms.DecimalField(required=False, min_value=0, max_value=10)
    company_name = forms.CharField(max_length=180, required=False)
    company_industry = forms.CharField(max_length=120, required=False)
    company_website = forms.URLField(required=False)
    faculty_designation = forms.CharField(max_length=120, required=False)
    recruiter_designation = forms.CharField(max_length=120, required=False)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "username", "password1", "password2", "role", "phone")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_company_name(self):
        name = self.cleaned_data["company_name"].strip()
        if name and Company.objects.filter(name__iexact=name).exists():
            raise forms.ValidationError("This company is already registered. Contact the Placement Admin to join its recruiter team.")
        return name

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get("role")
        if role == "Faculty":
            cleaned["department"] = cleaned.get("faculty_department")
            cleaned["designation"] = cleaned.get("faculty_designation", "").strip()
        elif role == "Recruiter":
            cleaned["designation"] = cleaned.get("recruiter_designation", "").strip()
        if role in ("Student", "Faculty") and not cleaned.get("department"):
            target_field = "faculty_department" if role == "Faculty" else "department"
            self.add_error(target_field, "Select your department.")
        if role == "Student":
            roll_number = cleaned.get("roll_number", "").strip()
            if not roll_number:
                self.add_error("roll_number", "Enter your student roll number.")
            elif StudentProfile.objects.filter(roll_number__iexact=roll_number).exists():
                self.add_error("roll_number", "This roll number is already registered.")
            if cleaned.get("cgpa") is None:
                self.add_error("cgpa", "Enter your current CGPA.")
        if role == "Recruiter":
            if not cleaned.get("company_name", "").strip():
                self.add_error("company_name", "Enter your company name.")
            if not cleaned.get("company_industry", "").strip():
                self.add_error("company_industry", "Select or enter your industry.")
            if not cleaned.get("designation"):
                self.add_error("designation", "Enter your job title.")
        return cleaned


class StudentSkillForm(forms.ModelForm):
    class Meta:
        model = StudentSkill
        fields = ("skill", "level", "source", "evidence_url", "evidence_file")
        widgets = {
            "skill": forms.Select(attrs={"class": "form-control"}),
            "level": forms.Select(choices=[(i, f"Level {i}") for i in range(1, 6)]),
            "source": forms.Select(),
            "evidence_url": forms.URLInput(attrs={"placeholder": "https://"}),
            "evidence_file": forms.ClearableFileInput(),
        }


class WeeklyLogForm(forms.ModelForm):
    class Meta:
        model = WeeklyLog
        fields = ("work_summary", "hours", "student_signature")
        widgets = {
            "work_summary": forms.Textarea(attrs={"rows": 4, "placeholder": "Summarize your work, outcomes and blockers for this week"}),
            "hours": forms.NumberInput(attrs={"min": 1, "max": 80}),
            "student_signature": forms.TextInput(attrs={"placeholder": "Type your full name to sign"}),
        }

    def clean_hours(self):
        hours = self.cleaned_data["hours"]
        if not 1 <= hours <= 80:
            raise forms.ValidationError("Weekly hours must be between 1 and 80.")
        return hours


class ChallengeSubmissionForm(forms.ModelForm):
    code_solution = forms.CharField(
        required=False,
        max_length=20000,
        widget=forms.Textarea(attrs={"rows": 10, "spellcheck": "false", "class": "challenge-code"}),
    )

    class Meta:
        model = ChallengeSubmission
        fields = ("repository_url", "code_solution", "response")
        widgets = {
            "repository_url": forms.URLInput(attrs={"placeholder": "https://github.com/..."}),
            "response": forms.Textarea(attrs={"rows": 4, "placeholder": "Describe your solution and submission"}),
        }
