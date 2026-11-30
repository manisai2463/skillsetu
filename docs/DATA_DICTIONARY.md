# SkillSetu Data Dictionary

## accounts.Department
| Field | Type | Key/Constraint | Description |
|---|---|---|---|
| id | Integer | Primary key | Department identifier |
| name | VARCHAR(120) | Unique | Department name |
| code | VARCHAR(20) | Unique | Short department code |

## accounts.User
| Field | Type | Key/Constraint | Description |
|---|---|---|---|
| id | Integer | Primary key | User identifier |
| username | VARCHAR | Unique | Login name |
| password | VARCHAR | Required | Hashed password |
| role | VARCHAR(20) | Choice | Student, Faculty, Recruiter or PlacementAdmin |
| phone | VARCHAR(20) | Optional | Contact number |

## accounts.Company
| Field | Type | Key/Constraint | Description |
|---|---|---|---|
| id | Integer | Primary key | Company identifier |
| name | VARCHAR(180) | Unique | Registered company name |
| status | VARCHAR(12) | Choice | Pending, Approved or Rejected |
| industry | VARCHAR(120) | Required | Industry category |

## accounts.StudentProfile
| Field | Type | Key/Constraint | Description |
|---|---|---|---|
| id | Integer | Primary key | Profile identifier |
| user | ForeignKey | One-to-one | Owning user |
| department | ForeignKey | Protect | Academic department |
| roll_number | VARCHAR(30) | Unique | Student roll number |
| cgpa | Decimal(4,2) | 0–10 | Academic grade point average |
| passport_uuid | UUID | Unique | Public passport identifier |

## accounts.FacultyProfile
| Field | Type | Key/Constraint | Description |
|---|---|---|---|
| user | ForeignKey | One-to-one | Owning user |
| department | ForeignKey | Protect | Department |
| supervised_students | ManyToMany | Optional | Assigned students |

## accounts.RecruiterProfile
| Field | Type | Key/Constraint | Description |
|---|---|---|---|
| user | ForeignKey | One-to-one | Owning user |
| company | ForeignKey | Protect | Employing company |
| designation | VARCHAR(120) | Optional | Recruiter role |

## skills.SkillCategory and skills.Skill
Categories have unique names. Skills belong to a category and have unique names.

## skills.Course and skills.CourseSkill
CourseSkill is a unique course–skill through relationship carrying target level (1–5).

## skills.StudentSkill
Unique by student and skill. Stores level (1–5), evidence source, URL/file evidence, verification authority, verification state (`Pending`, `Verified`, `Rejected`) and refresh date. Only fresh verified skills count toward matching or public passports.

## opportunities.Opportunity
Stores type, description, stipend, CTC, deadline, CGPA minimum, location, positions and active status. Departments have a many-to-many eligibility relationship.

## opportunities.OpportunitySkill
Unique opportunity–skill through relationship storing minimum level and weight.

## applications.Application
Unique student–opportunity relationship storing stage and match score.

## applications.ApplicationStageLog
Stores before/after stage, actor and timestamp for complete pipeline history.

## applications.InterviewSlot
Stores scheduled time, mode and location for an application interview.

## internships.Internship
Stores student, opportunity, mentor and period.

## internships.WeeklyLog
Stores week, summary, hours, signature, previous/current SHA-256 hashes and mentor sign-off, signer and sign-off time.

## internships.InternshipEvaluation and internships.Certificate
Evaluation scores are stored per internship. Certificates use unique UUID identifiers and optional PDF files.

## challenges.LiveChallenge and challenges.ChallengeSubmission
Challenges relate to companies and skills. Submissions are unique by challenge/student and store written response, optional repository URL, optional JavaScript source and score. Challenge source runs only in the isolated browser-side sandbox.

## curriculum.CurriculumProposal
Stores department, faculty, course, rationale, skills and approval status.

## curriculum.IndustryEndorsement
Unique proposal–company endorsement with supporting comment.

## curriculum.MoU and curriculum.GuestLectureRequest
Store collaboration agreement and guest lecture workflow records.

## curriculum.CompanyReview
Stores five ratings, comment and moderation status; unique by company/student.

## core.Notification
Stores recipient, title, message, optional route, read state and timestamp.
