# Task 6 | Findings and control register

Severity reflects fictional local data. Owners are proposed responsibilities. Results for the isolated deployment apply only to port 18000. No row asserts that an untested exploit succeeded.

| ID | Finding | Severity | Asset | Evidence | Business impact | Recommended fix | Owner | Retest |
|---|---|---|---|---|---|---|---|---|
| 01 | Security weakness, baseline accepted all five reads | Low | Credits API | [Before](evidence/before.txt), [after](evidence/after.txt), [edge](evidence/edge.txt) | Repeated reads consume capacity | Retain separate polling and credit budgets | Backend | 3 accepted and 2 rejected in each limited run |
| 02 | Security weakness, cache and MIME directives absent in baseline | Low | Client responses | [Before](evidence/before.txt), [live](evidence/live.txt) | Responses may be retained or interpreted inconsistently | Keep explicit response headers | Backend | Both headers observed |
| 03 | Security weakness, original shared demo account | Medium | Account balances and jobs | [Identity modes](authentication-authorization-tests.md) | Shared clients lack separate identities | Use mandatory identity deployment for multi-user use | API owner | Port 18000 policy checks passed. Port 8000 remains shared. |
| 04 | Informational observation, runtime role separation | Informational | PostgreSQL | [Grants](evidence/grants.txt), [settlement](evidence/worker.txt) | Service-specific writes reduce accidental changes | Maintain grant assertions during migrations | Database owner | Selected assertions passed |
| 05 | Informational observation, single-use challenge | Informational | Generation | [Client flow](evidence/challenge.txt) | Scripted clients can still complete a freshness check | Add managed bot controls before public use | Platform | Valid retries passed. Human verification absent. |
| 06 | Not applicable, simulated result URI | N/A | Object storage | [Storage scope](database-security-assessment.md) | No generated video object in the demo | Require private storage before integrating real videos | Product | N/A |
| 07 | Not yet tested, browser and privileged interfaces | Unrated | Other clients | [Client scope](frontend-security-assessment.md) | No assurance for separate clients or admin workflows | Review separately if deployed | Application owner | Pending |
