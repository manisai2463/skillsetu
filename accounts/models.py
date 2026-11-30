from django.db import models

# Create your models here.
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import Q
from django.utils import timezone
import uuid


class Department(models.Model):
    name = models.CharField(max_length=120, unique=True)
    code = models.CharField(max_length=20, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "Student", "Student"
        FACULTY = "Faculty", "Faculty"
        RECRUITER = "Recruiter", "Recruiter"
        ADMIN = "PlacementAdmin", "Placement Admin"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    phone = models.CharField(max_length=20, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)

    class Meta:
        ordering = ["last_name", "first_name"]


class Company(models.Model):
    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        APPROVED = "Approved", "Approved"
        REJECTED = "Rejected", "Rejected"

    name = models.CharField(max_length=180, unique=True)
    website = models.URLField(blank=True)
    industry = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    approved_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def approve(self):
        self.status = self.Status.APPROVED
        self.approved_at = timezone.now()
        self.save(update_fields=["status", "approved_at"])


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile")
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="students")
    roll_number = models.CharField(max_length=30, unique=True)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    year = models.PositiveSmallIntegerField(default=1)
    bio = models.TextField(blank=True)
    passport_uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    profile_completion = models.PositiveSmallIntegerField(default=20)

    class Meta:
        ordering = ["roll_number"]
        constraints = [models.CheckConstraint(check=Q(cgpa__gte=0, cgpa__lte=10), name="student_cgpa_range")]

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.roll_number})"


class FacultyProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="faculty_profile")
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="faculty")
    designation = models.CharField(max_length=120, default="Assistant Professor")
    supervised_students = models.ManyToManyField(StudentProfile, blank=True, related_name="supervisors")

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class RecruiterProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="recruiter_profile")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="recruiters")
    designation = models.CharField(max_length=120, blank=True)

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.company}"
