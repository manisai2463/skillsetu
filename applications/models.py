from django.db import models

# Create your models here.
from django.db import models
from accounts.models import StudentProfile, User
from opportunities.models import Opportunity


class Application(models.Model):
    class Stage(models.TextChoices):
        APPLIED = "Applied", "Applied"
        SHORTLISTED = "Shortlisted", "Shortlisted"
        INTERVIEW = "Interview", "Interview"
        OFFER = "Offer", "Offer"
        JOINED = "Joined", "Joined"
        REJECTED = "Rejected", "Rejected"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="applications")
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="applications")
    stage = models.CharField(max_length=20, choices=Stage.choices, default=Stage.APPLIED)
    match_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("student", "opportunity")
        ordering = ["-applied_at"]

    def transition_to(self, stage, actor=None, note=""):
        allowed = {
            self.Stage.APPLIED: (self.Stage.SHORTLISTED, self.Stage.REJECTED),
            self.Stage.SHORTLISTED: (self.Stage.INTERVIEW, self.Stage.REJECTED),
            self.Stage.INTERVIEW: (self.Stage.OFFER, self.Stage.REJECTED),
            self.Stage.OFFER: (self.Stage.JOINED, self.Stage.REJECTED),
            self.Stage.JOINED: (),
            self.Stage.REJECTED: (),
        }
        if stage not in allowed[self.stage]:
            raise ValueError(f"Cannot transition from {self.stage} to {stage}")
        old_stage = self.stage
        self.stage = stage
        self.save(update_fields=["stage", "updated_at"])
        ApplicationStageLog.objects.create(application=self, from_stage=old_stage, to_stage=stage, actor=actor, note=note)

    def __str__(self):
        return f"{self.student} - {self.opportunity.title}"


class ApplicationStageLog(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="stage_logs")
    from_stage = models.CharField(max_length=20)
    to_stage = models.CharField(max_length=20)
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)
    note = models.TextField(blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-changed_at"]


class InterviewSlot(models.Model):
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="interviews")
    scheduled_at = models.DateTimeField()
    mode = models.CharField(max_length=30, default="Online")
    location = models.CharField(max_length=180, blank=True)
    feedback = models.TextField(blank=True)

    class Meta:
        ordering = ["scheduled_at"]

    def __str__(self):
        return f"{self.application} @ {self.scheduled_at}"
