from django.db import models

# Create your models here.
from django.db import models
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
from accounts.models import StudentProfile, User


class SkillCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    icon = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Skill(models.Model):
    name = models.CharField(max_length=120, unique=True)
    category = models.ForeignKey(SkillCategory, on_delete=models.PROTECT, related_name="skills")
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["category__name", "name"]

    def __str__(self):
        return self.name


class Course(models.Model):
    code = models.CharField(max_length=30, unique=True)
    title = models.CharField(max_length=180)
    department = models.ForeignKey("accounts.Department", on_delete=models.PROTECT, related_name="courses")
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.title}"


class CourseSkill(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="course_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="course_links")
    target_level = models.PositiveSmallIntegerField(default=3)

    class Meta:
        unique_together = ("course", "skill")
        ordering = ["course__code", "skill__name"]
        constraints = [models.CheckConstraint(check=Q(target_level__gte=1, target_level__lte=5), name="course_skill_level_range")]

    def __str__(self):
        return f"{self.course.code}: {self.skill.name}"


class StudentSkill(models.Model):
    class Source(models.TextChoices):
        COURSE = "course", "Course"
        PROJECT = "project", "Project"
        CHALLENGE = "challenge", "Challenge"
        INTERNSHIP = "internship", "Internship"
        CERTIFICATE = "certificate", "Certificate"

    class VerificationStatus(models.TextChoices):
        PENDING = "Pending", "Pending"
        VERIFIED = "Verified", "Verified"
        REJECTED = "Rejected", "Rejected"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="student_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="student_skills")
    level = models.PositiveSmallIntegerField(default=1)
    source = models.CharField(max_length=20, choices=Source.choices, default=Source.COURSE)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name="verified_student_skills")
    verification_status = models.CharField(max_length=10, choices=VerificationStatus.choices, default=VerificationStatus.PENDING)
    evidence_url = models.URLField(blank=True)
    evidence_file = models.FileField(upload_to="skill-evidence/", blank=True, null=True)
    last_refreshed = models.DateField(default=timezone.now)

    class Meta:
        unique_together = ("student", "skill")
        ordering = ["-level", "skill__name"]
        constraints = [models.CheckConstraint(check=Q(level__gte=1, level__lte=5), name="student_skill_level_range")]

    def __str__(self):
        return f"{self.student.roll_number} - {self.skill.name}: {self.level}"

    @property
    def is_decayed(self):
        return timezone.now().date() - self.last_refreshed > timedelta(days=365)
