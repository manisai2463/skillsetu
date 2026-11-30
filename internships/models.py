from django.db import models

# Create your models here.
from django.db import models
from django.utils import timezone
from accounts.models import StudentProfile, User
from opportunities.models import Opportunity
from hashlib import sha256
import uuid


class Internship(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="internships")
    opportunity = models.ForeignKey(Opportunity, on_delete=models.PROTECT, related_name="internships")
    mentor = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name="mentored_internships")
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    status = models.CharField(max_length=30, default="Active")

    class Meta:
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.student} - {self.opportunity.title}"


class WeeklyLog(models.Model):
    internship = models.ForeignKey(Internship, on_delete=models.CASCADE, related_name="weekly_logs")
    week_number = models.PositiveSmallIntegerField()
    work_summary = models.TextField()
    hours = models.PositiveSmallIntegerField(default=40)
    student_signature = models.CharField(max_length=128)
    mentor_signed = models.BooleanField(default=False)
    mentor_signed_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name="signed_weekly_logs")
    mentor_signed_at = models.DateTimeField(blank=True, null=True)
    previous_hash = models.CharField(max_length=64, blank=True)
    current_hash = models.CharField(max_length=64, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("internship", "week_number")
        ordering = ["week_number"]

    def save(self, *args, **kwargs):
        if not self.previous_hash:
            previous = WeeklyLog.objects.filter(
                internship=self.internship,
                week_number__lt=self.week_number,
            ).order_by("-week_number").first()
            self.previous_hash = previous.current_hash if previous else "0" * 64
        payload = f"{self.internship_id}|{self.week_number}|{self.work_summary}|{self.hours}|{self.student_signature}|{self.previous_hash}"
        self.current_hash = sha256(payload.encode()).hexdigest()
        super().save(*args, **kwargs)

    def verify_integrity(self):
        expected = sha256(
            f"{self.internship_id}|{self.week_number}|{self.work_summary}|{self.hours}|{self.student_signature}|{self.previous_hash}".encode()
        ).hexdigest()
        previous = WeeklyLog.objects.filter(
            internship=self.internship,
            week_number__lt=self.week_number,
        ).order_by("-week_number").first()
        expected_previous = previous.current_hash if previous else "0" * 64
        return self.current_hash == expected and self.previous_hash == expected_previous

    def __str__(self):
        return f"Week {self.week_number} - {self.internship}"


class InternshipEvaluation(models.Model):
    internship = models.OneToOneField(Internship, on_delete=models.CASCADE, related_name="evaluation")
    technical_score = models.PositiveSmallIntegerField(default=0)
    communication_score = models.PositiveSmallIntegerField(default=0)
    professionalism_score = models.PositiveSmallIntegerField(default=0)
    overall_comment = models.TextField(blank=True)
    signed_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="internship_evaluations")
    signed_at = models.DateTimeField(auto_now_add=True)


class Certificate(models.Model):
    internship = models.OneToOneField(Internship, on_delete=models.CASCADE, related_name="certificate")
    certificate_uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    issued_at = models.DateField(default=timezone.now)
    pdf = models.FileField(upload_to="certificates/", blank=True)

    def __str__(self):
        return str(self.certificate_uuid)
