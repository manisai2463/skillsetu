from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Department, StudentProfile, FacultyProfile, RecruiterProfile, Company


class LogoutTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="logout-test", password="test-password")

    def test_post_logs_user_out_and_redirects_home(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_dashboard_logout_control_posts_with_csrf(self):
        self.user.role = "Student"
        self.user.save(update_fields=["role"])
        self.client.force_login(self.user)
        response = self.client.get(reverse("student_dashboard"))
        self.assertContains(response, 'action="/accounts/logout/"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

    def test_login_accepts_registered_email_address(self):
        self.user.email = "logout-test@example.com"
        self.user.save(update_fields=["email"])
        response = self.client.post(reverse("login"), {
            "username": "logout-test@example.com",
            "password": "test-password",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(str(self.client.session["_auth_user_id"]), str(self.user.pk))


class RoleRegistrationTests(TestCase):
    def setUp(self):
        self.department = Department.objects.create(name="Computer Science", code="CSE")
        self.password = "A-strong-unusual-Password-3827!"

    def account_data(self, role, username):
        return {
            "first_name": "Taylor",
            "last_name": "Example",
            "email": f"{username}@example.com",
            "username": username,
            "password1": self.password,
            "password2": self.password,
            "role": role,
        }

    def test_student_registration_requires_academic_fields_and_creates_profile(self):
        data = self.account_data("Student", "student-role")
        data.update({"department": self.department.pk, "roll_number": "CSE-2026-1", "cgpa": "8.2"})
        response = self.client.post(reverse("register"), data)
        self.assertRedirects(response, reverse("student_dashboard"))
        profile = StudentProfile.objects.get(user__username="student-role")
        self.assertEqual(profile.department, self.department)
        self.assertEqual(profile.cgpa, Decimal("8.2"))

    def test_faculty_registration_creates_faculty_profile(self):
        data = self.account_data("Faculty", "faculty-role")
        data.update({"faculty_department": self.department.pk, "faculty_designation": "Lecturer"})
        response = self.client.post(reverse("register"), data)
        self.assertRedirects(response, reverse("faculty_dashboard"))
        profile = FacultyProfile.objects.get(user__username="faculty-role")
        self.assertEqual(profile.designation, "Lecturer")

    def test_recruiter_registration_creates_pending_company_and_profile(self):
        data = self.account_data("Recruiter", "recruiter-role")
        data.update({
            "company_name": "Example Industries",
            "company_industry": "Manufacturing",
            "company_website": "https://example.com",
            "recruiter_designation": "Talent Lead",
        })
        response = self.client.post(reverse("register"), data)
        self.assertRedirects(response, reverse("recruiter_dashboard"))
        profile = RecruiterProfile.objects.get(user__username="recruiter-role")
        self.assertEqual(profile.company.status, Company.Status.PENDING)
        self.assertEqual(profile.designation, "Talent Lead")

    def test_student_registration_rejects_missing_student_fields(self):
        data = self.account_data("Student", "incomplete-student")
        response = self.client.post(reverse("register"), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username="incomplete-student").exists())
