from django.db import models

# Create your models here.
from django.db import models
from django.utils import timezone
from accounts.models import Department, Company, FacultyProfile
from skills.models import Course, Skill


class CurriculumProposal(models.Model):
    class Status(models.TextChoices):
        DRAFT = "Draft", "Draft"
        SUBMITTED = "Submitted", "Submitted"
        REVIEW = "In Review", "In Review"
        APPROVED = "Approved", "Approved"

    title = models.CharField(max_length=180)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="curriculum_proposals")
    faculty = models.ForeignKey(FacultyProfile, on_delete=models.CASCADE, related_name="curriculum_proposals")
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="curriculum_proposals")
    rationale = models.TextField()
    proposed_skills = models.ManyToManyField(Skill, related_name="curriculum_proposals")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class IndustryEndorsement(models.Model):
    proposal = models.ForeignKey(CurriculumProposal, on_delete=models.CASCADE, related_name="endorsements")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="endorsements")
    comment = models.TextField()
    endorsed = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("proposal", "company")
        ordering = ["-created_at"]


class MoU(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="mous")
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="mous")
    title = models.CharField(max_length=180)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.title} - {self.company.name}"


class GuestLectureRequest(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="guest_lecture_requests")
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="guest_lecture_requests")
    topic = models.CharField(max_length=180)
    proposed_date = models.DateField()
    status = models.CharField(max_length=20, default="Pending")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["proposed_date"]

    def __str__(self):
        return self.topic


class CompanyReview(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="reviews")
    student = models.ForeignKey("accounts.StudentProfile", on_delete=models.CASCADE, related_name="company_reviews")
    stipend_honesty = models.PositiveSmallIntegerField(default=3)
    mentor_quality = models.PositiveSmallIntegerField(default=3)
    work_relevance = models.PositiveSmallIntegerField(default=3)
    comment = models.TextField(blank=True)
    moderation_status = models.CharField(max_length=20, default="Pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("company", "student")
