from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from accounts.models import Department, StudentProfile, Company
from skills.models import SkillCategory, Skill, StudentSkill
from challenges.models import LiveChallenge, ChallengeSubmission


class ChallengeGradingTests(TestCase):
    def setUp(self):
        department = Department.objects.create(name="CSE", code="CSE")
        user = get_user_model().objects.create_user(username="student")
        self.student = StudentProfile.objects.create(user=user, department=department, roll_number="S1")
        company = Company.objects.create(name="Demo Co", industry="Technology")
        self.challenge = LiveChallenge.objects.create(company=company, title="Challenge", description="x", deadline=timezone.now().date())
        category = SkillCategory.objects.create(name="Data")
        self.skill = Skill.objects.create(name="Python", category=category)
        self.challenge.skills.add(self.skill)

    def test_passing_grade_creates_student_skill(self):
        submission = ChallengeSubmission.objects.create(challenge=self.challenge, student=self.student, response="Done")
        submission.grade(80)
        self.assertTrue(StudentSkill.objects.filter(student=self.student, skill=self.skill, source="challenge").exists())
