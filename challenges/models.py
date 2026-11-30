from django.db import models

# Create your models here.
from django.db import models
from django.utils import timezone
from accounts.models import Company, StudentProfile
from skills.models import Skill


class LiveChallenge(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="challenges")
    title = models.CharField(max_length=180)
    description = models.TextField()
    skills = models.ManyToManyField(Skill, related_name="challenges")
    deadline = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class ChallengeSubmission(models.Model):
    challenge = models.ForeignKey(LiveChallenge, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="challenge_submissions")
    repository_url = models.URLField(blank=True)
    code_solution = models.TextField(blank=True)
    response = models.TextField()
    score = models.PositiveSmallIntegerField(blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("challenge", "student")
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.student} - {self.challenge.title}"

    def grade(self, score, grader=None):
        if not 0 <= score <= 100:
            raise ValueError("Score must be between 0 and 100")
        self.score = score
        self.save(update_fields=["score"])
        if score >= 60:
            from skills.models import StudentSkill
            level = min(5, max(1, 1 + score // 20))
            verifier_id = grader.pk if grader else self.challenge.company.recruiters.values_list("user_id", flat=True).first()
            for skill in self.challenge.skills.all():
                StudentSkill.objects.update_or_create(
                    student=self.student,
                    skill=skill,
                    defaults={
                        "level": level,
                        "source": StudentSkill.Source.CHALLENGE,
                        "last_refreshed": timezone.now().date(),
                        "evidence_url": self.repository_url,
                        "verified_by_id": verifier_id,
                        "verification_status": StudentSkill.VerificationStatus.VERIFIED if verifier_id else StudentSkill.VerificationStatus.PENDING,
                    },
                )
