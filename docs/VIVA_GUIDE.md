# SkillSetu Viva Guide

## Five-minute demonstration
1. Open `/` and present the public identity, navigation and opportunity marketplace.
2. Sign in as `student1 / demo123`; show role-specific dashboard, passport and opportunity matching.
3. Sign in as `faculty1 / demo123`; show student supervision and verification workflows.
4. Sign in as `recruiter1 / demo123`; show ranked candidates and recruitment pipeline.
5. Sign in as `admin / demo123`; show company approval, department analytics and exports.

## Role demonstrations
- **Student:** skill evidence, verified passport, eligibility-aware recommendations, applications, hash-chained weekly logs and challenge submissions.
- **Faculty:** real department cohort, skill verification/rejection, mentor log sign-off and curriculum proposals.
- **Recruiter:** company approval workflow, opportunity publishing, live applicant pipeline, bulk shortlisting, interview scheduling and challenge grading.
- **PlacementAdmin:** company approvals, placement KPIs, department performance and exports.

## Matching algorithm
`score = sum(weight * min(student_level / required_level, 1)) / sum(weights) * 100`.

CGPA and department constraints determine eligibility. Each skill produces a match ratio, with missing and weak skills identified for remediation.

## Weekly-log hash chain
Every log links to the previous log using `SHA-256(internship_id | week | summary | hours | signature | previous_hash)`. Recalculating each hash detects insertion or modification.

## Security
CSRF protection, password hashing, Django authentication, role checks, server-side authorization, unique constraints and protected foreign keys are used. Recruiter company data remains pending until approved.

The challenge solution runner executes JavaScript in a sandboxed browser iframe and time-limited Web Worker. It is not a server-side compiler; submitted source is never executed by Django and network access is blocked inside the runner.

## Database normalisation
Entities are separated by responsibility. Junction models resolve many-to-many relationships, including opportunity skills and course skills. Repeating values use foreign keys and every through entity has a clear purpose.

## Scalability
SQLite is development-ready; environment-based PostgreSQL settings can be configured. Query indexing, pagination, service separation and selective loading support horizontal production evolution.

## 25 likely viva questions
1. **Why Django 5?** Mature MVC-style framework with security and ORM support.
2. **What is a custom user model?** It extends Django auth with role and profile data.
3. **How are role permissions enforced?** Server-side role guards and role-specific routes.
4. **Why separate profile models?** They isolate role-specific attributes while normalizing identity.
5. **What is 3NF?** Each non-key field depends only on the key and not other non-key fields.
6. **What is a through model?** A join entity carrying relationship attributes such as weight.
7. **What is a Skill Passport?** A public verified profile with UUID and QR verification.
8. **How does skill decay work?** Evidence older than 365 days no longer contributes to matching.
9. **How are missing skills found?** Required skills with no fresh student record appear in missing list.
10. **How are weak skills found?** Fresh records below required level produce weak skills.
11. **Why weighted matching?** Important skills contribute more to the final score.
12. **How is CGPA validated?** Opportunity and student decimal fields are compared during matching.
13. **How are department requirements enforced?** Eligibility checks compare student department against allowed departments.
14. **How does recruiter ranking work?** Ranked by weighted match score and eligibility.
15. **How do application stages change?** A transition service enforces an ordered stage graph.
16. **Why hash-chain logs?** Tamper-evident historical integrity.
17. **What is certificate verification?** A unique UUID resolves the issued certificate record.
18. **How does challenge grading create evidence?** Passing submissions update or create StudentSkill.
19. **What is HTMX used for?** Partial UI updates without a JavaScript framework.
20. **How are charts fed real data?** Django context serializes database aggregates to Chart.js.
21. **How does Company Trust Ledger work?** Student ratings are stored with moderation status.
22. **How are passwords reset?** Django secure token-based reset flow.
23. **How is PostgreSQL prepared?** Database settings can be overridden with environment variables.
24. **How is demo data rerun safely?** Stable keys and `get_or_create` / `update_or_create`.
25. **What are the future enhancements?** ML ranking, SSO, mobile apps and external learning-provider integrations.
