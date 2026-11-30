from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView, PasswordResetView
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView
from .forms import LoginForm, RegistrationForm
from .models import StudentProfile, FacultyProfile, RecruiterProfile, Company


class SkillSetuLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy("dashboard")


class SkillSetuLogoutView(LogoutView):
    pass


class RegistrationView(CreateView):
    form_class = RegistrationForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("login")

    @transaction.atomic
    def form_valid(self, form):
        user = form.save(commit=False)
        user.role = form.cleaned_data["role"]
        user.save()
        role = user.role
        if role == "Student":
            StudentProfile.objects.create(
                user=user,
                department=form.cleaned_data["department"],
                roll_number=form.cleaned_data["roll_number"].strip(),
                cgpa=form.cleaned_data["cgpa"],
            )
        elif role == "Faculty":
            FacultyProfile.objects.create(
                user=user,
                department=form.cleaned_data["department"],
                designation=form.cleaned_data["designation"] or "Assistant Professor",
            )
        elif role == "Recruiter":
            company, _ = Company.objects.get_or_create(
                name=form.cleaned_data["company_name"].strip(),
                defaults={
                    "industry": form.cleaned_data["company_industry"].strip(),
                    "website": form.cleaned_data["company_website"],
                },
            )
            RecruiterProfile.objects.create(
                user=user,
                company=company,
                designation=form.cleaned_data["designation"],
            )
            messages.info(self.request, "Your recruiter account is awaiting Placement Admin approval.")
        if form.cleaned_data.get("phone"):
            user.phone = form.cleaned_data["phone"]
            user.save(update_fields=["phone"])
        login(self.request, user)
        if role in ("Student", "Faculty", "Recruiter"):
            messages.success(self.request, "Account created successfully.")
            return redirect({
                "Student": "student_dashboard",
                "Faculty": "faculty_dashboard",
                "Recruiter": "recruiter_dashboard",
            }[role])
        return super().form_valid(form)


class SkillSetuPasswordResetView(PasswordResetView):
    template_name = "accounts/password_reset.html"
    email_template_name = "accounts/password_reset_email.txt"
    success_url = reverse_lazy("password_reset_done")
