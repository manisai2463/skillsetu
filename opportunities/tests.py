from django.test import TestCase

# Create your tests here.
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from accounts.models import Department, StudentProfile, Company
from skills.models import SkillCategory, Skill, StudentSkill
from opportunities.models import Opportunity, OpportunitySkill
from opportunities.services import calculate_match
from datetime import timedelta


class MatchingEngineTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Computer Science", code="CSE")
        self.student_user = get_user_model().objects.create_user(username="s", role="Student")
        self.student = StudentProfile.objects.create(user=self.student_user, department=self.department, roll_number="S1", cgpa=8)
        category = SkillCategory.objects.create(name="Programming")
        self.python = Skill.objects.create(name="Python", category=category)
        self.sql = Skill.objects.create(name="SQL", category=category)
        company = Company.objects.create(name="Test Company", industry="Technology")
        self.opportunity = Opportunity.objects.create(company=company, title="Developer", opportunity_type="Job", description="x", deadline=timezone.now().date(), cgpa_minimum=7)
        self.opportunity.departments.add(self.department)

    def test_weighted_match_and_breakdown(self):
        OpportunitySkill.objects.create(opportunity=self.opportunity, skill=self.python, minimum_level=4, weight=3)
        OpportunitySkill.objects.create(opportunity=self.opportunity, skill=self.sql, minimum_level=2, weight=1)
        StudentSkill.objects.create(
            student=self.student,
            skill=self.python,
            level=2,
            verified_by=self.student_user,
            verification_status=StudentSkill.VerificationStatus.VERIFIED,
        )
        result = calculate_match(self.student, self.opportunity)
        self.assertEqual(result["score"], 37.5)

    def test_cgpa_eligibility(self):
        self.student.cgpa = 6
        OpportunitySkill.objects.create(opportunity=self.opportunity, skill=self.python, minimum_level=1)
        result = calculate_match(self.student, self.opportunity)
        self.assertFalse(result["eligible"])

    def test_eligibility_is_checked_when_no_skills_are_required(self):
        self.student.cgpa = 6
        self.student.save(update_fields=["cgpa"])
        result = calculate_match(self.student, self.opportunity)
        self.assertFalse(result["eligible"])

    def test_department_eligibility(self):
        other = Department.objects.create(name="Mechanical", code="ME")
        OpportunitySkill.objects.create(opportunity=self.opportunity, skill=self.python, minimum_level=1)
        self.student.department = other
        result = calculate_match(self.student, self.opportunity)
        self.assertFalse(result["eligible"])

    def test_skill_decay(self):
        student_skill = StudentSkill.objects.create(
            student=self.student,
            skill=self.python,
            level=5,
            verified_by=self.student_user,
            verification_status=StudentSkill.VerificationStatus.VERIFIED,
        )
        student_skill.last_refreshed = timezone.now().date() - timedelta(days=366)
        student_skill.save()
        OpportunitySkill.objects.create(opportunity=self.opportunity, skill=self.python, minimum_level=3)
        result = calculate_match(self.student, self.opportunity)
        self.assertEqual(result["score"], 0)
