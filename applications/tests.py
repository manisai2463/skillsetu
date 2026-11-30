from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from accounts.models import Department, StudentProfile, Company
from opportunities.models import Opportunity
from applications.models import Application


class ApplicationTransitionTests(TestCase):
    def setUp(self):
        department = Department.objects.create(name="CSE", code="CSE")
        user = get_user_model().objects.create_user(username="student")
        student = StudentProfile.objects.create(user=user, department=department, roll_number="S1")
        company = Company.objects.create(name="Test Company", industry="Technology")
        opportunity = Opportunity.objects.create(company=company, title="Role", opportunity_type="Job", description="x", deadline=timezone.now().date())
        self.application = Application.objects.create(student=student, opportunity=opportunity)

    def test_valid_transition_creates_history(self):
        self.application.transition_to(Application.Stage.SHORTLISTED)
        self.assertEqual(self.application.stage, Application.Stage.SHORTLISTED)
        self.assertEqual(self.application.stage_logs.count(), 1)

    def test_invalid_transition_is_rejected(self):
        with self.assertRaises(ValueError):
            self.application.transition_to(Application.Stage.JOINED)
