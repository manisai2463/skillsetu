# Project Report Outline

## Abstract
SkillSetu is a Django-based academia–industry collaboration platform for skill evidence, opportunity matching, internship tracking, challenges and placement analytics.

## 1. Introduction
Explain employability, skill visibility and fragmented placement processes.

## 2. Problem Statement
Universities, recruiters and students lack one verified, measurable source of skills and placement activity.

## 3. Objectives
- Create role-specific workspaces.
- Verify and track skill evidence.
- Provide explainable opportunity matching.
- Monitor application and internship outcomes.
- Export placement intelligence.

## 4. Literature Review
Compare learning management systems, placement portals and recruitment platforms.

## 5. Existing System Comparison
| Feature | Traditional Portal | SkillSetu |
|---|---|---|
| Skill evidence | CV/self-assessment | Verified passport |
| Matching | Manual filtering | Weighted explainable score |
| Internship logs | Email/files | Hash-chained logs |
| Analytics | Static reports | Real-time dashboards |

## 6. SRS
Document actors, use cases, functional and non-functional requirements.

## 7. System Architecture
Browser → Django URLs/views/templates → service modules → Django ORM → SQLite/PostgreSQL.

## 8. ER Diagram
```mermaid
erDiagram
  User ||--o| StudentProfile : has
  StudentProfile ||--o{ StudentSkill : owns
  Skill ||--o{ StudentSkill : measured_by
  Opportunity ||--o{ OpportunitySkill : requires
  Skill ||--o{ OpportunitySkill : defines
  StudentProfile ||--o{ Application : submits
  Opportunity ||--o{ Application : receives
  Application ||--o{ ApplicationStageLog : records
  StudentProfile ||--o{ Internship : performs
  Internship ||--o{ WeeklyLog : records
  Internship ||--o| Certificate : earns
  LiveChallenge ||--o{ ChallengeSubmission : receives
  Company ||--o{ Opportunity : publishes
  Department ||--o{ StudentProfile : includes
```

## 9. DFD
- Level 0: SkillSetu exchanges data with students, faculty, recruiters and placement administrators.
- Level 1: authentication, skill profile, matching, application, internship, challenge and analytics processes.

## 10. Use-Case and Sequence Diagrams
Add Mermaid diagrams for login, application transition and challenge grading.

## 11. Database Schema
Document models and constraints in `DATA_DICTIONARY.md`.

## 12. Implementation
Describe Django apps, custom user model, service modules, templates and JavaScript visualizations. Faculty reviews skill evidence and weekly logs; recruiters manage opportunities, applications, interviews and challenges. Challenge JavaScript source is executed only in a time-limited browser sandbox.

## 13. Testing
Include 20 test cases: matching, eligibility, decay, stage transitions, hash chains, challenge grading, permissions and certificate verification.

## 14. Screenshots Checklist
Homepage, login, registration, each dashboard, passport, candidate table, analytics, mobile view and error pages.

## 15. Limitations and Future Scope
Limitations include local hosting and rules-based matching. Future work includes ML ranking, SSO, notifications and mobile applications.

## References
Django 5 documentation, Python, Chart.js, D3.js, HTMX, Lucide and OWASP guidance.
