from django.test import TestCase

# Create your tests here.
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from accounts.models import Company, Department, FacultyProfile, RecruiterProfile, StudentProfile
from applications.models import Application
from challenges.models import ChallengeSubmission, LiveChallenge
from curriculum.models import CurriculumProposal
from internships.models import Internship, WeeklyLog
from opportunities.models import Opportunity
from skills.models import Course, Skill, SkillCategory, StudentSkill


class StudentWorkspaceTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Computer Science", code="CSE")
        self.user = get_user_model().objects.create_user(username="student", password="test-pass", first_name="Sam", role="Student")
        self.profile = StudentProfile.objects.create(user=self.user, department=self.department, roll_number="CSE100", cgpa=8)
        self.faculty_user = get_user_model().objects.create_user(username="faculty", role="Faculty")
        FacultyProfile.objects.create(user=self.faculty_user, department=self.department)
        self.company = Company.objects.create(name="Approved Co", industry="Technology", status=Company.Status.APPROVED)
        category = SkillCategory.objects.create(name="Engineering")
        self.skill = Skill.objects.create(name="Python", category=category)
        self.opportunity = Opportunity.objects.create(
            company=self.company,
            title="Python Intern",
            opportunity_type=Opportunity.Type.INTERNSHIP,
            description="Build Python software",
            deadline=timezone.now().date(),
            cgpa_minimum=7,
        )
        self.challenge = LiveChallenge.objects.create(
            company=self.company,
            title="Python Challenge",
            description="Build a working solution",
            deadline=timezone.now().date(),
        )
        self.challenge.skills.add(self.skill)
        self.client.force_login(self.user)

    def test_student_pages_render_real_section_templates(self):
        pages = ("skills", "passport", "opportunities", "applications", "internships", "challenges")
        for page in pages:
            response = self.client.get(reverse("student_page", kwargs={"page": page}))
            self.assertEqual(response.status_code, 200, page)
            self.assertTemplateUsed(response, f"internal/student/{page}.html")

    def test_dashboard_progress_indicator_uses_exact_profile_completion(self):
        response = self.client.get(reverse("student_dashboard"))
        self.assertContains(response, 'aria-valuenow="20"')
        self.assertContains(response, 'style="width:20%"')

    def test_dashboard_and_student_pages_redirect_anonymous_users_to_login(self):
        self.client.logout()
        for path in (reverse("faculty_dashboard"), reverse("recruiter_dashboard"), reverse("admin_dashboard"), reverse("student_page", kwargs={"page": "skills"})):
            response = self.client.get(path)
            self.assertRedirects(response, f"{reverse('login')}?next={path}")

    def test_adding_skill_saves_evidence_and_notifies_faculty(self):
        response = self.client.post(reverse("student_page", kwargs={"page": "skills"}), {
            "skill": self.skill.pk,
            "level": 3,
            "source": StudentSkill.Source.PROJECT,
            "evidence_url": "https://example.com/project",
        })
        self.assertRedirects(response, reverse("student_page", kwargs={"page": "skills"}))
        student_skill = StudentSkill.objects.get(student=self.profile, skill=self.skill)
        self.assertEqual(student_skill.level, 3)
        self.assertIsNone(student_skill.verified_by)
        self.assertEqual(student_skill.verification_status, StudentSkill.VerificationStatus.PENDING)
        self.assertEqual(self.faculty_user.notifications.count(), 1)

    def test_applying_creates_application_with_match_score(self):
        response = self.client.post(reverse("student_page", kwargs={"page": "opportunities"}), {
            "opportunity_id": self.opportunity.pk,
        })
        self.assertRedirects(response, reverse("student_page", kwargs={"page": "applications"}))
        application = Application.objects.get(student=self.profile, opportunity=self.opportunity)
        self.assertEqual(application.stage, Application.Stage.APPLIED)
        self.assertEqual(application.match_score, 100)
        self.assertEqual(self.client.get(reverse("student_page", kwargs={"page": "applications"})).status_code, 200)

    def test_student_can_submit_chained_internship_log(self):
        internship = Internship.objects.create(
            student=self.profile,
            opportunity=self.opportunity,
            start_date=timezone.now().date(),
            status="Active",
        )
        response = self.client.post(reverse("student_page", kwargs={"page": "internships"}), {
            "internship_id": internship.pk,
            "work_summary": "Built and tested a feature.",
            "hours": 40,
            "student_signature": "Sam Student",
        })
        self.assertRedirects(response, reverse("student_page", kwargs={"page": "internships"}))
        log = WeeklyLog.objects.get(internship=internship, week_number=1)
        self.assertEqual(log.previous_hash, "0" * 64)
        self.assertEqual(len(log.current_hash), 64)
        self.assertFalse(log.mentor_signed)
        self.assertEqual(self.client.get(reverse("student_page", kwargs={"page": "internships"})).status_code, 200)

    def test_student_can_submit_challenge(self):
        response = self.client.post(reverse("student_page", kwargs={"page": "challenges"}), {
            "challenge_id": self.challenge.pk,
            "repository_url": "https://github.com/student/project",
            "code_solution": "console.log('solution')",
            "response": "Implemented the challenge solution.",
        })
        self.assertRedirects(response, reverse("student_page", kwargs={"page": "challenges"}))
        submission = ChallengeSubmission.objects.get(challenge=self.challenge, student=self.profile)
        self.assertEqual(submission.code_solution, "console.log('solution')")
        self.assertEqual(self.client.get(reverse("student_page", kwargs={"page": "challenges"})).status_code, 200)


class FacultyRecruiterOperationsTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Computer Science", code="CSE")
        User = get_user_model()
        self.faculty_user = User.objects.create_user(username="faculty-ops", password="test-pass", role="Faculty")
        self.faculty = FacultyProfile.objects.create(user=self.faculty_user, department=self.department)
        self.student_user = User.objects.create_user(username="student-ops", password="test-pass", role="Student", first_name="Jordan")
        self.student = StudentProfile.objects.create(user=self.student_user, department=self.department, roll_number="CSE-OPS", cgpa=8)
        self.faculty.supervised_students.add(self.student)
        self.company = Company.objects.create(name="Recruiter Ops Co", industry="Technology", status=Company.Status.APPROVED)
        self.recruiter_user = User.objects.create_user(username="recruiter-ops", password="test-pass", role="Recruiter")
        from accounts.models import RecruiterProfile
        RecruiterProfile.objects.create(user=self.recruiter_user, company=self.company, designation="Talent Partner")
        category = SkillCategory.objects.create(name="Software")
        self.skill = Skill.objects.create(name="Backend Engineering", category=category)
        self.opportunity = Opportunity.objects.create(
            company=self.company,
            title="Backend Engineer",
            opportunity_type=Opportunity.Type.JOB,
            description="Build backend services",
            deadline=timezone.now().date() + timedelta(days=30),
            cgpa_minimum=6,
        )
        self.opportunity.opportunity_skills.create(skill=self.skill, minimum_level=1, weight=1)

    def test_role_specific_pages_render(self):
        for role, username, pages in (
            ("Faculty", "faculty-ops", ("students", "verifications", "internships", "curriculum")),
            ("Recruiter", "recruiter-ops", ("opportunities", "candidates", "challenges", "profile")),
            ("PlacementAdmin", None, ("companies",)),
        ):
            if username:
                user = get_user_model().objects.get(username=username)
            else:
                user = get_user_model().objects.create_user(username="placement-ops", role=role, is_staff=True)
            self.client.force_login(user)
            for page in pages:
                response = self.client.get(reverse(f"{role.lower()}_page", kwargs={"page": page}) if role != "PlacementAdmin" else reverse("admin_page", kwargs={"page": page}))
                self.assertEqual(response.status_code, 200, f"{role} {page}")

    def test_faculty_can_verify_skill_and_student_is_notified(self):
        student_skill = StudentSkill.objects.create(
            student=self.student,
            skill=self.skill,
            level=4,
            source="project",
            evidence_url="https://example.com/evidence",
        )
        self.client.force_login(self.faculty_user)
        verification_page = self.client.get(reverse("faculty_page", kwargs={"page": "verifications"}))
        self.assertContains(verification_page, "Backend Engineering")
        response = self.client.post(reverse("faculty_page", kwargs={"page": "verifications"}), {
            "student_skill_id": student_skill.pk,
            "action": "verify",
        })
        self.assertRedirects(response, reverse("faculty_page", kwargs={"page": "verifications"}))
        student_skill.refresh_from_db()
        self.assertEqual(student_skill.verification_status, StudentSkill.VerificationStatus.VERIFIED)
        self.assertEqual(student_skill.verified_by, self.faculty_user)
        self.assertTrue(self.student_user.notifications.filter(title="Skill verified").exists())

    def test_faculty_can_sign_off_hash_valid_internship_log(self):
        internship = Internship.objects.create(
            student=self.student,
            opportunity=self.opportunity,
            mentor=self.faculty_user,
            start_date=timezone.now().date(),
        )
        log = WeeklyLog.objects.create(
            internship=internship,
            week_number=1,
            work_summary="Completed service implementation.",
            hours=38,
            student_signature="Jordan",
        )
        self.client.force_login(self.faculty_user)
        review_page = self.client.get(reverse("faculty_page", kwargs={"page": "internships"}))
        self.assertContains(review_page, "Completed service implementation.")
        response = self.client.post(reverse("faculty_page", kwargs={"page": "internships"}), {"weekly_log_id": log.pk})
        self.assertRedirects(response, reverse("faculty_page", kwargs={"page": "internships"}))
        log.refresh_from_db()
        self.assertTrue(log.mentor_signed)
        self.assertEqual(log.mentor_signed_by, self.faculty_user)
        self.assertTrue(log.verify_integrity())

    def test_student_application_appears_in_recruiter_dashboard_and_candidate_queue(self):
        self.client.force_login(self.student_user)
        self.client.post(reverse("student_page", kwargs={"page": "opportunities"}), {"opportunity_id": self.opportunity.pk})
        self.client.force_login(self.recruiter_user)
        dashboard = self.client.get(reverse("recruiter_dashboard"))
        self.assertContains(dashboard, "Jordan")
        self.assertContains(dashboard, "Backend Engineer")
        candidates = self.client.get(reverse("recruiter_page", kwargs={"page": "candidates"}))
        self.assertContains(candidates, "Jordan")
        self.assertContains(candidates, "Backend Engineer")

    def test_recruiter_can_shortlist_and_schedule_interview(self):
        application = Application.objects.create(student=self.student, opportunity=self.opportunity, match_score=100)
        self.client.force_login(self.recruiter_user)
        response = self.client.post(reverse("recruiter_page", kwargs={"page": "candidates"}), {
            "action": "shortlist",
            "application_ids": [str(application.pk)],
        })
        self.assertRedirects(response, reverse("recruiter_page", kwargs={"page": "candidates"}))
        application.refresh_from_db()
        self.assertEqual(application.stage, Application.Stage.SHORTLISTED)
        self.client.post(reverse("recruiter_page", kwargs={"page": "candidates"}), {
            "action": "schedule_interview",
            "application_id": application.pk,
            "scheduled_at": "2030-01-01T10:00",
            "mode": "Online",
            "location": "Video call",
        })
        application.refresh_from_db()
        self.assertEqual(application.stage, Application.Stage.INTERVIEW)
        self.assertEqual(application.interviews.count(), 1)
        self.assertEqual(self.client.get(reverse("recruiter_page", kwargs={"page": "candidates"})).status_code, 200)
        self.client.post(reverse("recruiter_page", kwargs={"page": "candidates"}), {
            "action": "offer",
            "application_ids": [str(application.pk)],
        })
        application.refresh_from_db()
        self.assertEqual(application.stage, Application.Stage.OFFER)
        self.client.force_login(self.student_user)
        self.client.post(reverse("student_page", kwargs={"page": "applications"}), {
            "action": "accept_offer",
            "application_id": application.pk,
        })
        application.refresh_from_db()
        self.assertEqual(application.stage, Application.Stage.JOINED)

    def test_recruiter_can_create_and_grade_challenge(self):
        self.client.force_login(self.recruiter_user)
        response = self.client.post(reverse("recruiter_page", kwargs={"page": "challenges"}), {
            "title": "API Design Challenge",
            "description": "Implement a documented API.",
            "skills": [self.skill.pk],
            "deadline": (timezone.now().date() + timedelta(days=20)).isoformat(),
        })
        self.assertRedirects(response, reverse("recruiter_page", kwargs={"page": "challenges"}))
        challenge = LiveChallenge.objects.get(title="API Design Challenge")
        submission = ChallengeSubmission.objects.create(
            challenge=challenge,
            student=self.student,
            response="Implemented API.",
            code_solution="console.log('done')",
        )
        self.client.post(reverse("recruiter_page", kwargs={"page": "challenges"}), {
            "action": "grade",
            "submission_id": submission.pk,
            "score": 85,
        })
        evidence = StudentSkill.objects.get(student=self.student, skill=self.skill)
        self.assertEqual(evidence.verification_status, StudentSkill.VerificationStatus.VERIFIED)
        self.assertEqual(evidence.verified_by, self.recruiter_user)
        self.assertContains(self.client.get(reverse("recruiter_page", kwargs={"page": "challenges"})), "API Design Challenge")

    def test_recruiter_can_publish_an_opportunity_with_skill_requirements(self):
        self.client.force_login(self.recruiter_user)
        response = self.client.post(reverse("recruiter_page", kwargs={"page": "opportunities"}), {
            "title": "Graduate Backend Engineer",
            "opportunity_type": Opportunity.Type.JOB,
            "description": "Build APIs with the product engineering team.",
            "stipend": 0,
            "ctc": "8.00",
            "deadline": (timezone.now().date() + timedelta(days=30)).isoformat(),
            "cgpa_minimum": "7.0",
            "departments": [self.department.pk],
            "location": "Hybrid",
            "positions": 2,
            "required_skills": [self.skill.pk],
        })
        self.assertRedirects(response, reverse("recruiter_page", kwargs={"page": "opportunities"}))
        opportunity = Opportunity.objects.get(title="Graduate Backend Engineer")
        self.assertEqual(opportunity.company, self.company)
        self.assertTrue(opportunity.opportunity_skills.filter(skill=self.skill).exists())
        self.assertEqual(self.client.get(reverse("recruiter_page", kwargs={"page": "opportunities"})).status_code, 200)

    def test_faculty_can_submit_curriculum_proposal(self):
        course = Course.objects.create(code="CSE-210", title="Backend Systems", department=self.department)
        self.client.force_login(self.faculty_user)
        response = self.client.post(reverse("faculty_page", kwargs={"page": "curriculum"}), {
            "title": "Industry API Engineering",
            "course": course.pk,
            "rationale": "Employer feedback identified API design as a key skill.",
            "proposed_skills": [self.skill.pk],
        })
        self.assertRedirects(response, reverse("faculty_page", kwargs={"page": "curriculum"}))
        proposal = CurriculumProposal.objects.get(title="Industry API Engineering")
        self.assertEqual(proposal.faculty, self.faculty)
        self.assertEqual(proposal.status, CurriculumProposal.Status.SUBMITTED)
        self.assertTrue(proposal.proposed_skills.filter(pk=self.skill.pk).exists())
        self.assertContains(self.client.get(reverse("faculty_page", kwargs={"page": "curriculum"})), "Industry API Engineering")

    def test_placement_admin_can_approve_registered_company(self):
        pending_company = Company.objects.create(name="Awaiting Review Ltd", industry="Engineering")
        recruiter = get_user_model().objects.create_user(username="pending-recruiter", role="Recruiter")
        RecruiterProfile.objects.create(user=recruiter, company=pending_company, designation="Recruiter")
        admin = get_user_model().objects.create_user(username="placement-admin", role="PlacementAdmin")
        self.client.force_login(admin)
        response = self.client.post(reverse("admin_page", kwargs={"page": "companies"}), {
            "company_id": pending_company.pk,
            "action": "approve",
        })
        self.assertRedirects(response, reverse("admin_page", kwargs={"page": "companies"}))
        pending_company.refresh_from_db()
        self.assertEqual(pending_company.status, Company.Status.APPROVED)
        self.assertTrue(recruiter.notifications.filter(title="Company registration approved").exists())
        self.assertContains(self.client.get(reverse("admin_page", kwargs={"page": "companies"})), "Awaiting Review Ltd")
from datetime import timedelta
