from django.core.management.base import BaseCommand
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from django.db import transaction
import uuid
from datetime import timedelta
from accounts.models import Department, User, StudentProfile, FacultyProfile, Company, RecruiterProfile
from skills.models import SkillCategory, Skill, Course, CourseSkill, StudentSkill
from opportunities.models import Opportunity, OpportunitySkill
from applications.models import Application, InterviewSlot
from internships.models import Internship, WeeklyLog, Certificate
from challenges.models import LiveChallenge, ChallengeSubmission
from curriculum.models import CurriculumProposal, IndustryEndorsement
from core.models import Notification


class Command(BaseCommand):
    help = "Seed the SkillSetu demo database safely"

    @transaction.atomic
    def handle(self, *args, **options):
        departments = []
        for code, name in [("CSE", "Computer Science"), ("IT", "Information Technology"), ("ECE", "Electronics"), ("ME", "Mechanical")]:
            department, _ = Department.objects.update_or_create(code=code, defaults={"name": name})
            departments.append(department)

        admin, _ = User.objects.get_or_create(username="admin", defaults={"role": "PlacementAdmin", "is_staff": True, "is_superuser": True, "first_name": "Placement", "last_name": "Admin", "password": make_password("demo123")})

        faculty_users = []
        for i in range(1, 9):
            user, _ = User.objects.get_or_create(username=f"faculty{i}", defaults={"role": "Faculty", "first_name": f"Faculty{i}", "last_name": "Member", "password": make_password("demo123")})
            profile, _ = FacultyProfile.objects.get_or_create(user=user, defaults={"department": departments[(i-1)%4]})
            faculty_users.append(profile)

        categories = {}
        for name in ["Programming", "Data", "Cloud", "Design", "Business", "Core Engineering"]:
            category, _ = SkillCategory.objects.get_or_create(name=name)
            categories[name] = category

        skill_names = [
            ("Python","Programming"),("Java","Programming"),("C++","Programming"),("JavaScript","Programming"),("Django","Programming"),
            ("SQL","Data"),("Data Analysis","Data"),("Machine Learning","Data"),("Power BI","Data"),("Statistics","Data"),
            ("AWS","Cloud"),("Docker","Cloud"),("Kubernetes","Cloud"),("Linux","Cloud"),("Git","Cloud"),
            ("UI/UX","Design"),("Figma","Design"),("Communication","Business"),("Project Management","Business"),("Research","Business"),
            ("CAD","Core Engineering"),("Thermodynamics","Core Engineering"),("Embedded Systems","Core Engineering"),("VLSI","Core Engineering"),("Control Systems","Core Engineering"),
            ("React","Programming"),("Node.js","Programming"),("Tableau","Data"),("Agile","Business"),("Technical Writing","Business"),
        ]
        skills = []
        for name, category_name in skill_names:
            skill, _ = Skill.objects.get_or_create(name=name, defaults={"category": categories[category_name]})
            skills.append(skill)

        student_users = []
        for i in range(1, 41):
            user, _ = User.objects.get_or_create(username=f"student{i}", defaults={"role":"Student","first_name":f"Student{i}", "last_name":"Demo", "password":make_password("demo123")})
            profile, _ = StudentProfile.objects.get_or_create(user=user, defaults={"department": departments[(i-1)%4], "roll_number":f"SS{i:04d}", "cgpa":round(6.8+(i%13)*0.25,2), "year":1+(i%4)})
            student_users.append(profile)
            department_faculty = [member for member in faculty_users if member.department_id == profile.department_id]
            supervised_count = profile.department.students.filter(supervisors=department_faculty[0]).count()
            supervisor = department_faculty[supervised_count % len(department_faculty)]
            supervisor.supervised_students.add(profile)
            for j in range((i%6)+3):
                skill = skills[(i+j*3)%len(skills)]
                StudentSkill.objects.update_or_create(student=profile, skill=skill, defaults={"level":1+(i+j)%5,"source":["course","project","challenge"][(i+j)%3],"last_refreshed":timezone.now().date()-timedelta(days=(i+j)%430),"verified_by":admin,"verification_status":StudentSkill.VerificationStatus.VERIFIED})

        companies = []
        company_names = ["Tata Technologies","Infosys","Accenture","Wipro","Google","Amazon","Cisco","Siemens","Schneider Electric","Tech Mahindra"]
        industries = ["Engineering","IT Services","Consulting","IT Services","Technology","Technology","Networking","Industrial","Energy","IT Services"]
        for i, name in enumerate(company_names):
            company, _ = Company.objects.update_or_create(name=name, defaults={"industry":industries[i],"status": Company.Status.APPROVED if i != 9 else Company.Status.PENDING,"website":f"https://example{i+1}.com"})
            companies.append(company)

        for i in range(1,11):
            user, _ = User.objects.get_or_create(username=f"recruiter{i}", defaults={"role":"Recruiter","first_name":f"Recruiter{i}","last_name":"Demo","password":make_password("demo123")})
            RecruiterProfile.objects.get_or_create(user=user, defaults={"company":companies[(i-1)%len(companies)],"designation":"Talent Manager"})

        opportunities = []
        types = ["Internship","Job","Live Project","Guest Lecture"]
        titles = ["Software Engineering Intern","Graduate Data Analyst","Cloud Platform Trainee","Backend Developer","UI/UX Design Intern","AI Research Project","Automation Engineering","Cybersecurity Analyst","Product Strategy Intern","Embedded Systems Intern"]
        for i in range(25):
            opportunity, _ = Opportunity.objects.get_or_create(title=f"{titles[i%10]} - {i+1}", company=companies[i%10], defaults={
                "opportunity_type":types[i%4], "description":"Work on industry-relevant, mentor-led outcomes with a structured learning plan.",
                "stipend":15000+(i%5)*3000,"ctc":0 if i%4==0 else 4+(i%6),"deadline":timezone.now().date()+timedelta(days=30+(i%20)),
                "cgpa_minimum":6.5+(i%3)*0.5,"location":["Bengaluru","Pune","Hyderabad","Remote"][i%4],"positions":2+(i%5),"is_active":True,
            })
            opportunity.departments.set(departments[:2+(i%3)])
            for j in range(2+(i%3)):
                OpportunitySkill.objects.update_or_create(opportunity=opportunity,skill=skills[(i+j*4)%30],defaults={"minimum_level":1+(j%4),"weight":1+(j%3)})
            opportunities.append(opportunity)

        stages = [Application.Stage.APPLIED,Application.Stage.SHORTLISTED,Application.Stage.INTERVIEW,Application.Stage.OFFER,Application.Stage.JOINED,Application.Stage.REJECTED]
        for i, student in enumerate(student_users):
            for j, stage in enumerate(stages):
                opportunity = opportunities[(i+j*4)%25]
                application, _ = Application.objects.update_or_create(student=student, opportunity=opportunity, defaults={"stage":stage,"match_score":65+(i+j*3)%35})
                if stage == Application.Stage.INTERVIEW:
                    InterviewSlot.objects.get_or_create(application=application,defaults={"scheduled_at":timezone.now()+timedelta(days=2+i%5),"mode":"Online","location":"Microsoft Teams"})

        for i, student in enumerate(student_users[:2]):
            opportunity = opportunities[i]
            internship, _ = Internship.objects.get_or_create(student=student,opportunity=opportunity,defaults={"start_date":timezone.now().date()-timedelta(days=120),"end_date":timezone.now().date()-timedelta(days=30),"status":"Completed","mentor":User.objects.get(username=f"faculty{i+1}")})
            for week in range(1,9):
                WeeklyLog.objects.update_or_create(internship=internship,week_number=week,defaults={"work_summary":f"Completed planned engineering tasks for week {week}.","hours":35+week,"student_signature":f"signature-{i}-{week}","mentor_signed":True})
            Certificate.objects.get_or_create(internship=internship,defaults={"certificate_uuid":uuid.uuid4()})

        for i in range(8):
            challenge, _ = LiveChallenge.objects.get_or_create(title=f"Industry Challenge {i+1}",company=companies[i%10],defaults={"description":"Build a practical solution and submit evidence for technical grading.","deadline":timezone.now().date()+timedelta(days=20+i)})
            challenge.skills.set(skills[i:i+3])
            student = student_users[i]
            submission, _ = ChallengeSubmission.objects.get_or_create(challenge=challenge,student=student,defaults={"repository_url":f"https://github.com/demo/student{i+1}","response":"Submitted implementation and documentation."})
            if submission.score is None:
                submission.grade(65+i*4)

        course, _ = Course.objects.get_or_create(code="CS-CUR-101", defaults={"title":"Modern Software Systems","department":departments[0],"description":"Industry-aligned software systems course"})
        for i in range(6):
            proposal, _ = CurriculumProposal.objects.get_or_create(title=f"Modern curriculum proposal {i+1}",department=departments[i%4],faculty=faculty_users[i%8],course=course,defaults={"rationale":"Industry demand analysis indicates this capability should be strengthened.","status":["Draft","Submitted","In Review","Approved"][i%4]})
            if i < 4:
                IndustryEndorsement.objects.get_or_create(proposal=proposal,company=companies[i],defaults={"comment":"Recommended for integration.","endorsed":True})

        for i, profile in enumerate(student_users[:12]):
            Notification.objects.get_or_create(user=profile.user,title=["New matching opportunity","Skill verification complete","Application update"][i%3],defaults={"message":"Open the dashboard to view the latest career readiness update.","link":"/student/dashboard/"})

        self.stdout.write(self.style.SUCCESS("Seed complete: 4 departments, 40 students, 8 faculty, 10 companies, 30 skills, 25 opportunities."))
        self.stdout.write("Demo: student1/demo123, faculty1/demo123, recruiter1/demo123, admin/demo123")


def timelike(days):
    return timezone.now().date()-timedelta(days=days)
