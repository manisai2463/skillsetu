from django.db import models

# Create your models here.
from django.db import models
from django.db.models import Q
from accounts.models import Company, Department
from skills.models import Skill


class Opportunity(models.Model):
    class Type(models.TextChoices):
        INTERNSHIP = "Internship", "Internship"
        JOB = "Job", "Job"
        LIVE_PROJECT = "Live Project", "Live Project"
        GUEST_LECTURE = "Guest Lecture", "Guest Lecture"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="opportunities")
    title = models.CharField(max_length=180)
    opportunity_type = models.CharField(max_length=20, choices=Type.choices)
    description = models.TextField()
    stipend = models.PositiveIntegerField(default=0)
    ctc = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    deadline = models.DateField()
    cgpa_minimum = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    departments = models.ManyToManyField(Department, blank=True, related_name="opportunities")
    location = models.CharField(max_length=120, default="Hybrid")
    positions = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["opportunity_type", "is_active"])]

    def __str__(self):
        return f"{self.title} — {self.company.name}"


class OpportunitySkill(models.Model):
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="opportunity_skills")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="opportunity_links")
    minimum_level = models.PositiveSmallIntegerField(default=1)
    weight = models.PositiveSmallIntegerField(default=1)

    class Meta:
        unique_together = ("opportunity", "skill")
        ordering = ["-weight", "skill__name"]
        constraints = [
            models.CheckConstraint(check=Q(minimum_level__gte=1, minimum_level__lte=5), name="opportunity_skill_level_range"),
            models.CheckConstraint(check=Q(weight__gte=1), name="opportunity_skill_weight_positive"),
        ]

    def __str__(self):
        return f"{self.opportunity.title}: {self.skill.name}"
