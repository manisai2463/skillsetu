from decimal import Decimal
from django.utils import timezone
from datetime import timedelta


def calculate_match(student, opportunity):
    links = opportunity.opportunity_skills.select_related("skill")
    eligible = True
    reasons = []
    if opportunity.cgpa_minimum and student.cgpa < opportunity.cgpa_minimum:
        eligible = False
        reasons.append(f"CGPA requirement not met: {opportunity.cgpa_minimum} required")
    if opportunity.departments.exists() and student.department not in opportunity.departments.all():
        eligible = False
        reasons.append("Department is not eligible")

    if not links.exists():
        return {
            "score": 100.0,
            "breakdown": [],
            "eligible": eligible,
            "missing": [],
            "weak": [],
            "reasons": reasons or ["No mandatory skills specified"],
        }

    total_weight = sum(link.weight for link in links)
    weighted_score = 0
    breakdown = []
    missing = []
    weak = []
    cutoff = timezone.now().date() - timedelta(days=365)

    for link in links:
        student_skill = student.student_skills.filter(skill=link.skill).first()
        level = (
            student_skill.level
            if student_skill
            and student_skill.verification_status == student_skill.VerificationStatus.VERIFIED
            and student_skill.last_refreshed >= cutoff
            else 0
        )
        ratio = min(level / link.minimum_level, 1)
        weighted_score += link.weight * ratio
        item = {
            "skill": link.skill.name,
            "required": link.minimum_level,
            "student": level,
            "match": round(ratio * 100, 1),
        }
        breakdown.append(item)
        if level == 0:
            missing.append(link.skill.name)
        elif ratio < 1:
            weak.append(link.skill.name)

    score = weighted_score / total_weight * 100 if total_weight else 0
    return {
        "score": round(score, 1),
        "breakdown": breakdown,
        "eligible": eligible,
        "missing": missing,
        "weak": weak,
        "reasons": reasons,
    }
