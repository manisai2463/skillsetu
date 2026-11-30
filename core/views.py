from django.shortcuts import render

# Create your views here.
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone
from io import BytesIO
import base64
import qrcode
from accounts.models import User, Company, StudentProfile, Department, FacultyProfile, RecruiterProfile
from opportunities.models import Opportunity, OpportunitySkill
from opportunities.services import calculate_match
from applications.models import Application, InterviewSlot
from internships.models import Internship, WeeklyLog
from challenges.models import LiveChallenge, ChallengeSubmission
from skills.models import StudentSkill
from accounts.forms import StudentSkillForm, WeeklyLogForm, ChallengeSubmissionForm
from curriculum.models import CurriculumProposal
from skills.models import Course
from .forms import (
    OpportunityForm, CompanyProfileForm, InterviewScheduleForm, ChallengeForm,
    SubmissionGradeForm, CurriculumProposalForm,
)
from .models import Notification


def describe_form_errors(form):
    return "; ".join(
        f"{field if field != '__all__' else 'Form'}: {', '.join(errors)}"
        for field, errors in form.errors.items()
    )


def notify_user(user, title, message, link=""):
    Notification.objects.create(user=user, title=title, message=message, link=link)


def faculty_for_user(user):
    return get_object_or_404(FacultyProfile.objects.select_related("department"), user=user)


def recruiter_for_user(user):
    return get_object_or_404(RecruiterProfile.objects.select_related("company"), user=user)


class HomeView(TemplateView):
    template_name = "public/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["opportunities"] = Opportunity.objects.filter(is_active=True, company__status=Company.Status.APPROVED)[:6]
        context["stats"] = {
            "students": StudentProfile.objects.count(),
            "companies": Company.objects.filter(status=Company.Status.APPROVED).count(),
            "opportunities": Opportunity.objects.filter(is_active=True, company__status=Company.Status.APPROVED).count(),
            "placements": Application.objects.filter(stage=Application.Stage.JOINED).count(),
        }
        return context


class DashboardRedirectView(LoginRequiredMixin, View):
    def get(self, request):
        routes = {
            "Student": "student_dashboard",
            "Faculty": "faculty_dashboard",
            "Recruiter": "recruiter_dashboard",
            "PlacementAdmin": "admin_dashboard",
        }
        return redirect(routes.get(request.user.role, "student_dashboard"))


class RoleDashboardView(LoginRequiredMixin, TemplateView):
    required_role = None

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if self.required_role and request.user.role != self.required_role:
            return redirect("dashboard")
        return super().dispatch(request, *args, **kwargs)


class StudentDashboardView(RoleDashboardView):
    required_role = "Student"
    template_name = "dashboards/student.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = getattr(self.request.user, "student_profile", None)
        context["profile"] = profile
        context["verified_skill_count"] = profile.student_skills.filter(
            verification_status=StudentSkill.VerificationStatus.VERIFIED
        ).count() if profile else 0
        context["opportunities"] = Opportunity.objects.filter(
            is_active=True,
            company__status=Company.Status.APPROVED,
            deadline__gte=timezone.now().date(),
        )[:4]
        context["applications"] = Application.objects.filter(student=profile)[:5] if profile else []
        context["notifications"] = Notification.objects.filter(user=self.request.user)[:5]
        return context


class FacultyDashboardView(RoleDashboardView):
    required_role = "Faculty"
    template_name = "dashboards/faculty.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        faculty = faculty_for_user(self.request.user)
        students = faculty.supervised_students.select_related("user", "department")
        if not students.exists():
            students = StudentProfile.objects.filter(department=faculty.department).select_related("user", "department")
        student_ids = students.values_list("pk", flat=True)
        pending_skills = StudentSkill.objects.filter(
            student__in=student_ids,
            verification_status=StudentSkill.VerificationStatus.PENDING,
        ).select_related("student__user", "skill")
        pending_logs = WeeklyLog.objects.filter(
            internship__student__in=student_ids,
            mentor_signed=False,
        ).select_related("internship__student__user", "internship__opportunity")
        context.update({
            "faculty": faculty,
            "students": students,
            "pending_skills": pending_skills[:6],
            "pending_skill_count": pending_skills.count(),
            "pending_log_count": pending_logs.count(),
            "pending_logs": pending_logs[:5],
            "guidance_count": students.filter(Q(cgpa__lt=6.5) | Q(profile_completion__lt=50)).count(),
            "proposals": CurriculumProposal.objects.filter(department=faculty.department).order_by("-created_at")[:5],
            "skill_distribution": list(
                StudentSkill.objects.filter(student__in=student_ids, verification_status=StudentSkill.VerificationStatus.VERIFIED)
                .values("skill__category__name")
                .annotate(total=Count("id"))
                .order_by("skill__category__name")
            ),
        })
        context["notifications"] = Notification.objects.filter(user=self.request.user)[:5]
        return context


class RecruiterDashboardView(RoleDashboardView):
    required_role = "Recruiter"
    template_name = "dashboards/recruiter.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        recruiter = recruiter_for_user(self.request.user)
        company = recruiter.company
        opportunities = Opportunity.objects.filter(company=company)
        applications = Application.objects.filter(opportunity__company=company).select_related(
            "student__user", "student__department", "opportunity"
        )
        ranked_candidates = []
        for application in applications:
            match = calculate_match(application.student, application.opportunity)
            ranked_candidates.append({
                "application": application,
                "match_score": match["score"],
                "match": match,
            })
        ranked_candidates.sort(key=lambda item: item["match_score"], reverse=True)
        context.update({
            "recruiter": recruiter,
            "company": company,
            "opportunities": opportunities,
            "active_opportunity_count": opportunities.filter(is_active=True).count(),
            "application_count": applications.count(),
            "shortlisted_count": applications.filter(stage=Application.Stage.SHORTLISTED).count(),
            "interview_count": applications.filter(stage=Application.Stage.INTERVIEW).count(),
            "ranked_candidates": ranked_candidates[:5],
            "upcoming_interviews": InterviewSlot.objects.filter(application__opportunity__company=company, scheduled_at__gte=timezone.now()).select_related("application__student__user", "application__opportunity")[:5],
        })
        context["notifications"] = Notification.objects.filter(user=self.request.user)[:5]
        return context


class PlacementAdminDashboardView(RoleDashboardView):
    required_role = "PlacementAdmin"
    template_name = "dashboards/admin.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["metrics"] = {
            "students": StudentProfile.objects.count(),
            "faculty": User.objects.filter(role="Faculty").count(),
            "companies": Company.objects.count(),
            "pending": Company.objects.filter(status=Company.Status.PENDING).count(),
        }
        context["applications"] = Application.objects.select_related("student", "opportunity")[:8]
        context["departments"] = Department.objects.all()
        context["notifications"] = Notification.objects.filter(user=self.request.user)[:5]
        return context


class InternalPageView(LoginRequiredMixin, TemplateView):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        role_prefix = {"Student": "student", "Faculty": "faculty", "Recruiter": "recruiter", "PlacementAdmin": "admin"}
        if kwargs.get("page") and role_prefix.get(request.user.role) not in request.path:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_template_names(self):
        role = {
            "PlacementAdmin": "admin",
        }.get(self.request.user.role, self.request.user.role.lower())
        page = self.kwargs.get("page", "")
        return [f"internal/{role}/{page}.html", f"internal/{page}.html", "internal/base_page.html"]

    def get_student_profile(self):
        return get_object_or_404(StudentProfile, user=self.request.user)

    def post(self, request, *args, **kwargs):
        handlers_by_role = {
            "Student": {
                "skills": self.handle_skills_post,
                "opportunities": self.handle_opportunity_post,
                "internships": self.handle_internship_post,
                "challenges": self.handle_challenge_post,
                "applications": self.handle_student_application_action,
            },
            "Faculty": {
                "verifications": self.handle_skill_verification,
                "internships": self.handle_internship_signoff,
                "curriculum": self.handle_curriculum_proposal,
            },
            "Recruiter": {
                "opportunities": self.handle_recruiter_opportunity,
                "candidates": self.handle_candidate_action,
                "challenges": self.handle_recruiter_challenge,
                "profile": self.handle_company_profile,
            },
            "PlacementAdmin": {
                "companies": self.handle_company_approval,
            },
        }
        handlers = handlers_by_role.get(request.user.role, {})
        handler = handlers.get(kwargs.get("page"))
        if not handler:
            return redirect("dashboard")
        return handler(request)

    def handle_skill_verification(self, request):
        faculty = faculty_for_user(request.user)
        student_skill = get_object_or_404(
            StudentSkill.objects.select_related("student__user", "skill"),
            pk=request.POST.get("student_skill_id"),
            student__department=faculty.department,
            verification_status=StudentSkill.VerificationStatus.PENDING,
        )
        action = request.POST.get("action")
        if action == "verify":
            if not student_skill.evidence_url and not student_skill.evidence_file:
                messages.error(request, "The student must attach a project, certificate or other evidence before verification.")
                return redirect("faculty_page", page="verifications")
            student_skill.verification_status = StudentSkill.VerificationStatus.VERIFIED
            student_skill.verified_by = request.user
            student_skill.save(update_fields=["verification_status", "verified_by"])
            message = f"{student_skill.skill.name} was verified."
            notify_user(student_skill.student.user, "Skill verified", f"Your {student_skill.skill.name} skill was verified by faculty.", "/student/passport/")
        elif action == "reject":
            student_skill.verification_status = StudentSkill.VerificationStatus.REJECTED
            student_skill.verified_by = None
            student_skill.save(update_fields=["verification_status", "verified_by"])
            message = f"{student_skill.skill.name} was returned for revision."
            notify_user(student_skill.student.user, "Skill needs revision", f"Please update the evidence for {student_skill.skill.name} and resubmit it.", "/student/skills/")
        else:
            messages.error(request, "Choose verify or return for revision.")
            return redirect("faculty_page", page="verifications")
        messages.success(request, message)
        return redirect("faculty_page", page="verifications")

    def handle_internship_signoff(self, request):
        faculty = faculty_for_user(request.user)
        log = get_object_or_404(
            WeeklyLog.objects.select_related("internship__student__user"),
            pk=request.POST.get("weekly_log_id"),
            internship__student__department=faculty.department,
        )
        is_assigned_supervisor = faculty.supervised_students.filter(pk=log.internship.student_id).exists()
        if log.internship.mentor_id != request.user.id and not is_assigned_supervisor:
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        if log.mentor_signed:
            messages.info(request, "This weekly log has already been signed off.")
        elif not log.verify_integrity():
            messages.error(request, "This log's hash chain is invalid; it cannot be signed off.")
        else:
            signed_at = timezone.now()
            WeeklyLog.objects.filter(pk=log.pk).update(
                mentor_signed=True,
                mentor_signed_by=request.user,
                mentor_signed_at=signed_at,
            )
            notify_user(
                log.internship.student.user,
                "Internship log approved",
                f"Your week {log.week_number} log was signed off by your mentor.",
                "/student/internships/",
            )
            messages.success(request, f"Week {log.week_number} log signed off.")
        return redirect("faculty_page", page="internships")

    def handle_curriculum_proposal(self, request):
        faculty = faculty_for_user(request.user)
        form = CurriculumProposalForm(request.POST)
        form.fields["course"].queryset = Course.objects.filter(department=faculty.department)
        if form.is_valid():
            proposal = form.save(commit=False)
            proposal.faculty = faculty
            proposal.department = faculty.department
            proposal.status = CurriculumProposal.Status.SUBMITTED
            proposal.save()
            form.save_m2m()
            messages.success(request, "Curriculum proposal submitted for review.")
        else:
            messages.error(request, describe_form_errors(form))
        return redirect("faculty_page", page="curriculum")

    def handle_recruiter_opportunity(self, request):
        recruiter = recruiter_for_user(request.user)
        company = recruiter.company
        if company.status != Company.Status.APPROVED:
            messages.error(request, "Your company must be approved before you can publish opportunities.")
            return redirect("recruiter_page", page="opportunities")
        action = request.POST.get("action", "save")
        if action == "toggle":
            opportunity = get_object_or_404(Opportunity, pk=request.POST.get("opportunity_id"), company=company)
            opportunity.is_active = not opportunity.is_active
            opportunity.save(update_fields=["is_active"])
            messages.success(request, f"{opportunity.title} is now {'active' if opportunity.is_active else 'closed'}.")
            return redirect("recruiter_page", page="opportunities")
        opportunity = None
        if request.POST.get("opportunity_id"):
            opportunity = get_object_or_404(Opportunity, pk=request.POST["opportunity_id"], company=company)
        form = OpportunityForm(request.POST, instance=opportunity)
        if form.is_valid():
            opportunity = form.save(commit=False)
            opportunity.company = company
            opportunity.save()
            form.save_m2m()
            selected_skills = form.cleaned_data["required_skills"]
            opportunity.opportunity_skills.exclude(skill__in=selected_skills).delete()
            for skill in selected_skills:
                OpportunitySkill.objects.update_or_create(
                    opportunity=opportunity,
                    skill=skill,
                    defaults={"minimum_level": 1, "weight": 1},
                )
            messages.success(request, "Opportunity saved.")
        else:
            messages.error(request, describe_form_errors(form))
        return redirect("recruiter_page", page="opportunities")

    def handle_candidate_action(self, request):
        recruiter = recruiter_for_user(request.user)
        company = recruiter.company
        action = request.POST.get("action")
        if action == "schedule_interview":
            application = get_object_or_404(
                Application.objects.select_related("student__user", "opportunity"),
                pk=request.POST.get("application_id"),
                opportunity__company=company,
            )
            form = InterviewScheduleForm(request.POST)
            if form.is_valid() and application.stage in (Application.Stage.SHORTLISTED, Application.Stage.INTERVIEW):
                slot = form.save(commit=False)
                slot.application = application
                slot.save()
                if application.stage == Application.Stage.SHORTLISTED:
                    application.transition_to(Application.Stage.INTERVIEW, actor=request.user)
                notify_user(
                    application.student.user,
                    "Interview scheduled",
                    f"An interview for {application.opportunity.title} is scheduled for {slot.scheduled_at:%b %d, %Y %I:%M %p}.",
                    "/student/applications/",
                )
                messages.success(request, "Interview scheduled.")
            elif application.stage not in (Application.Stage.SHORTLISTED, Application.Stage.INTERVIEW):
                messages.error(request, "Shortlist the candidate before scheduling an interview.")
            else:
                messages.error(request, describe_form_errors(form))
            return redirect("recruiter_page", page="candidates")

        if action == "shortlist":
            target_stage = Application.Stage.SHORTLISTED
            eligible_stages = (Application.Stage.APPLIED,)
        elif action == "reject":
            target_stage = Application.Stage.REJECTED
            eligible_stages = (Application.Stage.APPLIED, Application.Stage.SHORTLISTED, Application.Stage.INTERVIEW)
        elif action == "offer":
            target_stage = Application.Stage.OFFER
            eligible_stages = (Application.Stage.INTERVIEW,)
        else:
            messages.error(request, "Unknown candidate action.")
            return redirect("recruiter_page", page="candidates")

        application_ids = request.POST.getlist("application_ids")
        if not application_ids:
            messages.info(request, "Select one or more candidates first.")
            return redirect("recruiter_page", page="candidates")
        with transaction.atomic():
            applications = Application.objects.select_for_update().filter(
                pk__in=application_ids,
                opportunity__company=company,
                stage__in=eligible_stages,
            ).select_related("student__user", "opportunity")
            changed = 0
            for application in applications:
                application.transition_to(target_stage, actor=request.user)
                action_label = {
                    Application.Stage.SHORTLISTED: "shortlisted",
                    Application.Stage.REJECTED: "rejected",
                    Application.Stage.OFFER: "received an offer",
                }[target_stage]
                notify_user(
                    application.student.user,
                    f"Application update: {action_label}",
                    f"Your application for {application.opportunity.title} has been {action_label}.",
                    "/student/applications/",
                )
                changed += 1
        if changed:
            messages.success(request, f"{changed} application(s) updated.")
        else:
            messages.info(request, "No selected applications can move to that stage.")
        return redirect("recruiter_page", page="candidates")

    def handle_recruiter_challenge(self, request):
        recruiter = recruiter_for_user(request.user)
        company = recruiter.company
        if company.status != Company.Status.APPROVED:
            messages.error(request, "Your company must be approved before managing challenges.")
            return redirect("recruiter_page", page="challenges")
        if request.POST.get("action") == "grade":
            submission = get_object_or_404(
                ChallengeSubmission.objects.select_related("challenge", "student__user"),
                pk=request.POST.get("submission_id"),
                challenge__company=company,
            )
            form = SubmissionGradeForm(request.POST)
            if form.is_valid():
                submission.grade(form.cleaned_data["score"], grader=request.user)
                notify_user(
                    submission.student.user,
                    "Challenge submission graded",
                    f"{submission.challenge.title} received a score of {submission.score}/100.",
                    "/student/challenges/",
                )
                messages.success(request, "Submission graded; passing scores add verified challenge skill evidence.")
            else:
                messages.error(request, describe_form_errors(form))
            return redirect("recruiter_page", page="challenges")
        form = ChallengeForm(request.POST)
        if form.is_valid():
            challenge = form.save(commit=False)
            challenge.company = company
            challenge.save()
            form.save_m2m()
            messages.success(request, "Challenge published.")
        else:
            messages.error(request, describe_form_errors(form))
        return redirect("recruiter_page", page="challenges")

    def handle_company_profile(self, request):
        recruiter = recruiter_for_user(request.user)
        form = CompanyProfileForm(request.POST, instance=recruiter.company)
        if form.is_valid():
            form.save()
            messages.success(request, "Company profile updated.")
        else:
            messages.error(request, describe_form_errors(form))
        return redirect("recruiter_page", page="profile")

    def handle_company_approval(self, request):
        if request.user.role != "PlacementAdmin":
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        company = get_object_or_404(Company, pk=request.POST.get("company_id"))
        action = request.POST.get("action")
        if action == "approve":
            company.approve()
        elif action == "reject":
            company.status = Company.Status.REJECTED
            company.save(update_fields=["status"])
        else:
            messages.error(request, "Choose approve or reject.")
            return redirect("admin_page", page="companies")
        for recruiter in company.recruiters.select_related("user"):
            notify_user(
                recruiter.user,
                f"Company registration {company.status.lower()}",
                f"{company.name} has been {company.status.lower()} by the Placement Admin.",
                "/recruiter/dashboard/",
            )
        messages.success(request, f"{company.name} {company.status.lower()}.")
        return redirect("admin_page", page="companies")

    def handle_skills_post(self, request):
        profile = self.get_student_profile()
        form = StudentSkillForm(request.POST, request.FILES)
        if form.is_valid():
            student_skill, _ = StudentSkill.objects.get_or_create(
                student=profile,
                skill=form.cleaned_data["skill"],
                defaults={"level": form.cleaned_data["level"], "source": form.cleaned_data["source"]},
            )
            student_skill.level = form.cleaned_data["level"]
            student_skill.source = form.cleaned_data["source"]
            student_skill.evidence_url = form.cleaned_data["evidence_url"]
            student_skill.evidence_file = form.cleaned_data.get("evidence_file")
            student_skill.last_refreshed = timezone.now().date()
            student_skill.verified_by = None
            student_skill.verification_status = StudentSkill.VerificationStatus.PENDING
            student_skill.save()
            for faculty_profile in FacultyProfile.objects.filter(department=profile.department).select_related("user"):
                Notification.objects.create(
                    user=faculty_profile.user,
                    title="Skill verification requested",
                    message=f"{profile.user.get_full_name()} submitted {student_skill.skill.name} for verification.",
                    link="/faculty/verifications/",
                )
            messages.success(request, "Skill saved and submitted for verification.")
        else:
            messages.error(request, describe_form_errors(form))
        return redirect("student_page", page="skills")

    def handle_opportunity_post(self, request):
        profile = self.get_student_profile()
        opportunity = get_object_or_404(
            Opportunity.objects.select_related("company"),
            pk=request.POST.get("opportunity_id"),
            is_active=True,
            company__status=Company.Status.APPROVED,
            deadline__gte=timezone.now().date(),
        )
        result = calculate_match(profile, opportunity)
        if not result["eligible"]:
            messages.error(request, "You do not meet this opportunity's eligibility requirements: " + "; ".join(result["reasons"]))
            return redirect("student_page", page="opportunities")
        application, created = Application.objects.get_or_create(
            student=profile,
            opportunity=opportunity,
            defaults={"match_score": result["score"]},
        )
        if created:
            messages.success(request, f"Application submitted to {opportunity.company.name}.")
            for recruiter in opportunity.company.recruiters.select_related("user"):
                Notification.objects.create(
                    user=recruiter.user,
                    title="New student application",
                    message=f"{profile.user.get_full_name()} applied for {opportunity.title}.",
                    link="/recruiter/dashboard/",
                )
        else:
            messages.info(request, "You have already applied to this opportunity.")
        return redirect("student_page", page="applications")

    def handle_student_application_action(self, request):
        profile = self.get_student_profile()
        application = get_object_or_404(
            Application.objects.select_related("opportunity"),
            pk=request.POST.get("application_id"),
            student=profile,
            stage=Application.Stage.OFFER,
        )
        action = request.POST.get("action")
        if action == "accept_offer":
            target_stage = Application.Stage.JOINED
            message = f"You accepted the offer for {application.opportunity.title}."
        elif action == "decline_offer":
            target_stage = Application.Stage.REJECTED
            message = f"You declined the offer for {application.opportunity.title}."
        else:
            messages.error(request, "Choose whether to accept or decline the offer.")
            return redirect("student_page", page="applications")
        application.transition_to(target_stage, actor=request.user)
        messages.success(request, message)
        return redirect("student_page", page="applications")

    def handle_internship_post(self, request):
        profile = self.get_student_profile()
        internship = get_object_or_404(Internship, pk=request.POST.get("internship_id"), student=profile, status="Active")
        form = WeeklyLogForm(request.POST)
        if form.is_valid():
            latest_week = internship.weekly_logs.order_by("-week_number").values_list("week_number", flat=True).first() or 0
            WeeklyLog.objects.create(
                internship=internship,
                week_number=latest_week + 1,
                work_summary=form.cleaned_data["work_summary"],
                hours=form.cleaned_data["hours"],
                student_signature=form.cleaned_data["student_signature"],
            )
            messages.success(request, f"Week {latest_week + 1} log submitted for mentor review.")
        else:
            messages.error(request, describe_form_errors(form))
        return redirect("student_page", page="internships")

    def handle_challenge_post(self, request):
        profile = self.get_student_profile()
        challenge = get_object_or_404(
            LiveChallenge,
            pk=request.POST.get("challenge_id"),
            is_active=True,
            deadline__gte=timezone.now().date(),
        )
        submission = ChallengeSubmission.objects.filter(challenge=challenge, student=profile).first()
        if submission and submission.score is not None:
            messages.error(request, "This submission has already been graded and can no longer be changed.")
            return redirect("student_page", page="challenges")
        form = ChallengeSubmissionForm(request.POST, instance=submission)
        if form.is_valid():
            submission = form.save(commit=False)
            submission.challenge = challenge
            submission.student = profile
            submission.save()
            messages.success(request, "Challenge submission saved successfully.")
        else:
            messages.error(request, describe_form_errors(form))
        return redirect("student_page", page="challenges")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        page = self.kwargs.get("page")
        role = self.request.user.role
        if role == "Student":
            profile = self.get_student_profile()
            context["profile"] = profile
            context["verified_skill_count"] = profile.student_skills.filter(
                verification_status=StudentSkill.VerificationStatus.VERIFIED
            ).count()
            if page == "skills":
                context["student_skills"] = profile.student_skills.select_related("skill", "verified_by")
                context["skill_form"] = StudentSkillForm()
            elif page == "passport":
                context["student_skills"] = profile.student_skills.filter(
                    verification_status=StudentSkill.VerificationStatus.VERIFIED
                ).select_related("skill", "verified_by")
                context["passport_url"] = self.request.build_absolute_uri(
                    reverse("public_passport", kwargs={"uuid": profile.passport_uuid})
                )
                image = qrcode.make(context["passport_url"])
                output = BytesIO()
                image.save(output, format="PNG")
                context["passport_qr"] = base64.b64encode(output.getvalue()).decode("ascii")
            elif page == "opportunities":
                search = self.request.GET.get("q", "").strip()
                opportunities = Opportunity.objects.filter(
                    is_active=True,
                    company__status=Company.Status.APPROVED,
                    deadline__gte=timezone.now().date(),
                ).select_related("company").prefetch_related("opportunity_skills__skill", "departments")
                if search:
                    opportunities = opportunities.filter(
                        Q(title__icontains=search) | Q(company__name__icontains=search)
                    )
                results = []
                applied_ids = set(profile.applications.values_list("opportunity_id", flat=True))
                for opportunity in opportunities.distinct()[:100]:
                    match = calculate_match(profile, opportunity)
                    results.append({"opportunity": opportunity, "match": match, "applied": opportunity.pk in applied_ids})
                context["opportunity_matches"] = results
                context["search_query"] = search
            elif page == "applications":
                context["applications"] = profile.applications.select_related(
                    "opportunity", "opportunity__company"
                ).prefetch_related("stage_logs", "interviews")
            elif page == "internships":
                internships = profile.internships.select_related(
                    "opportunity", "opportunity__company"
                ).prefetch_related("weekly_logs", "certificate")
                for internship in internships:
                    for log in internship.weekly_logs.all():
                        log.integrity_valid = log.verify_integrity()
                context["internships"] = internships
                context["weekly_log_form"] = WeeklyLogForm()
            elif page == "challenges":
                challenges = LiveChallenge.objects.filter(
                    is_active=True,
                    deadline__gte=timezone.now().date(),
                    company__status=Company.Status.APPROVED,
                ).select_related("company").prefetch_related("skills")
                submissions = {
                    submission.challenge_id: submission
                    for submission in ChallengeSubmission.objects.filter(student=profile, challenge__in=challenges)
                }
                context["challenge_items"] = [
                    {
                        "challenge": challenge,
                        "submission": submissions.get(challenge.pk),
                        "form": ChallengeSubmissionForm(instance=submissions.get(challenge.pk)),
                    }
                    for challenge in challenges
                ]
        elif role == "Faculty":
            faculty = faculty_for_user(self.request.user)
            context["faculty"] = faculty
            student_scope = StudentProfile.objects.filter(department=faculty.department).select_related("user", "department")
            if page == "students":
                context["student_records"] = student_scope.annotate(
                    verified_skills_count=Count(
                        "student_skills",
                        filter=Q(student_skills__verification_status=StudentSkill.VerificationStatus.VERIFIED),
                    )
                ).prefetch_related("student_skills", "applications", "internships")
            elif page == "verifications":
                context["pending_verifications"] = StudentSkill.objects.filter(
                    student__department=faculty.department,
                    verification_status=StudentSkill.VerificationStatus.PENDING,
                ).select_related("student__user", "skill").order_by("student__roll_number", "skill__name")
            elif page == "internships":
                logs = WeeklyLog.objects.filter(
                    internship__student__department=faculty.department,
                    mentor_signed=False,
                ).filter(
                    Q(internship__mentor=self.request.user) | Q(internship__student__supervisors=faculty)
                ).select_related("internship__student__user", "internship__opportunity", "internship__opportunity__company")
                for log in logs:
                    log.integrity_valid = log.verify_integrity()
                context["pending_logs"] = logs
            elif page == "curriculum":
                proposal_form = CurriculumProposalForm()
                proposal_form.fields["course"].queryset = Course.objects.filter(department=faculty.department)
                context["proposal_form"] = proposal_form
                context["proposals"] = CurriculumProposal.objects.filter(
                    department=faculty.department
                ).select_related("course", "faculty__user").prefetch_related("proposed_skills", "endorsements__company")
        elif role == "Recruiter":
            recruiter = recruiter_for_user(self.request.user)
            company = recruiter.company
            context["recruiter"] = recruiter
            context["company"] = company
            if page == "opportunities":
                opportunity = None
                if self.request.GET.get("edit"):
                    opportunity = get_object_or_404(Opportunity, pk=self.request.GET["edit"], company=company)
                opportunity_form = OpportunityForm(instance=opportunity)
                context["opportunity_form"] = opportunity_form
                context["editing_opportunity"] = opportunity
                context["company_opportunities"] = Opportunity.objects.filter(company=company).prefetch_related("departments", "opportunity_skills__skill")
            elif page == "candidates":
                applications = Application.objects.filter(
                    opportunity__company=company
                ).select_related("student__user", "student__department", "opportunity").prefetch_related("interviews")
                ranked = []
                for application in applications:
                    match = calculate_match(application.student, application.opportunity)
                    ranked.append({"application": application, "match": match})
                ranked.sort(key=lambda item: item["match"]["score"], reverse=True)
                context["ranked_applications"] = ranked
                context["interview_form"] = InterviewScheduleForm()
            elif page == "challenges":
                context["challenge_form"] = ChallengeForm()
                challenges = LiveChallenge.objects.filter(company=company).prefetch_related("skills")
                context["company_challenges"] = [
                    {
                        "challenge": challenge,
                        "submissions": challenge.submissions.select_related("student__user", "student__department"),
                    }
                    for challenge in challenges
                ]
            elif page == "profile":
                context["company_form"] = CompanyProfileForm(instance=company)
                context["company"] = company
        elif role == "PlacementAdmin" and page == "companies":
            context["companies"] = Company.objects.all().prefetch_related("recruiters__user")
        return context
