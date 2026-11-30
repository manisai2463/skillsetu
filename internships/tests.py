from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from hashlib import sha256
from accounts.models import Department, StudentProfile, Company
from opportunities.models import Opportunity
from internships.models import Internship, WeeklyLog


class HashChainTests(TestCase):
    def setUp(self):
        department = Department.objects.create(name="CSE", code="CSE")
        student_user = get_user_model().objects.create_user(username="student")
        self.student = StudentProfile.objects.create(user=student_user, department=department, roll_number="S10")
        mentor = get_user_model().objects.create_user(username="mentor")
        company = Company.objects.create(name="Test Company", industry="Technology")
        opportunity = Opportunity.objects.create(company=company, title="Internship", opportunity_type="Internship", description="x", deadline=timezone.now().date())
        self.internship = Internship.objects.create(student=self.student, opportunity=opportunity, mentor=mentor, start_date=timezone.now().date())

    def test_weekly_log_hash_chain(self):
        first = WeeklyLog.objects.create(internship=self.internship, week_number=1, work_summary="First week", hours=40, student_signature="signed")
        second = WeeklyLog.objects.create(internship=self.internship, week_number=2, work_summary="Second week", hours=42, student_signature="signed")
        payload = f"{self.internship.id}|1|First week|40|signed|{'0'*64}"
        self.assertEqual(first.current_hash, sha256(payload.encode()).hexdigest())
        self.assertEqual(second.previous_hash, first.current_hash)
