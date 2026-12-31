# Incident Postmortem: Production Video Generation Failure

**Incident ID:** EDXSO-INC-001  
**Severity:** SEV-1 (proposed classification)  
**Incident date:** Fictional scenario from the assignment  
**Duration:** 4 hours 5 minutes (10:05–14:10)  
**Status:** Previous frontend version restored; credit reconciliation pending.

## 1. Executive Summary

A frontend deployment introduced an incorrect API endpoint configuration. The production frontend attempted to send generation requests to `http://localhost:8000/api` instead of the production backend.

As a result, users could continue signing up, but video generation requests failed. Credits were deducted despite failed generations.

The issue was identified after a customer complaint through WhatsApp. The previous frontend version was manually restored at 14:10.

The incident resulted in 312 failed generations. Credit reconciliation and refunds were still pending at the time of rollback.

## 2. Customer and Business Impact

- 312 video generation attempts failed.
- Users experienced unsuccessful generation requests.
- Credits were deducted even though generation failed.
- Customers experienced service disruption and loss of confidence.
- Support received customer complaints through WhatsApp.
- The incident required manual rollback and subsequent credit reconciliation.

**Data loss:** Not established by the supplied incident information.

**Security breach:** No security breach is established by the supplied incident information.

## 3. Root Cause Analysis

The primary root cause was an incorrect API endpoint configured in the production frontend.

The deployed frontend referenced:

`http://localhost:8000/api`

The localhost address referred to the end user's machine rather than the production backend.

Consequently, the frontend could not communicate with the intended API service.

### Contributing factors

1. The deployment was performed manually.
2. Production API endpoint configuration was not validated before deployment.
3. No effective post-deployment generation smoke test detected the issue.
4. Automated monitoring did not identify the failed user journey before the first customer complaint.
5. Credit deduction and generation failure were not reconciled safely.

These are contributing-factor assessments based on the fictional incident and should be validated against deployment and application records in a real investigation.

## 4. Detection Gap

The incident began at 10:05, but the first customer complaint arrived at 12:40.

This indicates that the detection process did not identify the user-facing failure promptly.

Potential missing or ineffective controls include:

- Production API health checks.
- Frontend-to-backend synthetic generation tests.
- Alerts for elevated generation failures.
- Monitoring of credit deductions against generation outcomes.
- Automated deployment verification.

The intended improvement is to detect a failed generation journey automatically rather than depending on customer complaints.

## 5. Incident Timeline

| Time (IST) | Event |
|---|---|
| 10:05 | New frontend version deployed manually. |
| 10:20 | Generate Video requests begin failing while credits are deducted. |
| 12:40 | First customer complaint received through WhatsApp. |
| 13:30 | Incorrect localhost API URL identified. |
| 14:10 | Previous frontend version restored manually. |

## 6. Corrective and Preventive Actions

| Action | Owner | Priority |
|---|---|---|
| Move API endpoint configuration to environment variables. | Frontend Engineer | P0 |
| Add production build validation to reject localhost API URLs. | DevOps Engineer | P0 |
| Add automated frontend-to-backend smoke tests before and after deployment. | QA Engineer | P0 |
| Implement automated credit reconciliation and idempotent refunds for failed generations. | Backend Engineer | P0 |
| Introduce CI/CD deployment approval and rollback procedures. | DevOps Engineer | P1 |
| Configure alerts for generation failures and abnormal API error rates. | Monitoring/DevOps Engineer | P1 |
| Add synthetic monitoring for the complete generation journey. | SRE/DevOps Engineer | P1 |
| Document incident response and customer communication procedures. | Engineering Lead | P2 |

## 7. Affected User Identification and Credit Reconciliation

The engineering team should identify affected generation attempts during the incident window.

### Proposed reconciliation process

1. Identify generation records created during the affected deployment period.
2. Filter records with failed or abandoned generation status.
3. Identify the associated user IDs and generation job IDs.
4. Compare generation outcomes with the credit transaction ledger.
5. Identify credits deducted for unsuccessful generations.
6. Calculate the refund amount for each affected user.
7. Apply refunds through an auditable, idempotent transaction.
8. Verify that refunded credits are not issued twice.
9. Notify affected users after reconciliation is complete.

### Important safeguards

- Use generation job IDs as reconciliation references.
- Preserve an audit record of every refund.
- Do not refund successfully completed generations.
- Do not rely only on frontend error messages to determine whether a job failed.
- Verify database transactions before declaring reconciliation complete.

The total refund amount must be calculated from actual credit records; it cannot be determined from the 312 failed-generation count alone.

## 8. Prevention Through Deployment Controls and Testing

The following controls would help prevent or shorten a similar incident:

**Pre-deployment controls**
- Validate production environment variables.
- Reject localhost API URLs in production builds.
- Run frontend and backend integration tests.
- Require successful CI checks before deployment.

**Deployment controls**
- Use controlled CI/CD deployments.
- Introduce deployment approvals.
- Maintain a known-good release for rollback.
- Use health checks after deployment.

**Monitoring controls**
- Alert on increased API failures.
- Monitor generation job failure rates.
- Monitor credit reservation and settlement inconsistencies.
- Run synthetic generation checks.

**Recovery controls**
- Maintain documented rollback instructions.
- Reconcile affected generation jobs.
- Refund eligible credits through safe database transactions.
- Communicate service restoration and refund status to affected users.

## 9. Lessons Learned

1. Production configuration must be validated before deployment.
2. Manual deployment without automated verification increases operational risk.
3. Monitoring must cover the complete user journey, not just whether the API server is running.
4. Credit handling must remain consistent even when generation fails.
5. Rollback and credit reconciliation procedures should be documented and tested.

## 10. Conclusion

The incident demonstrates how an incorrect frontend configuration can interrupt a critical production workflow and create financial inconsistencies.

Environment validation, automated deployment checks, end-to-end monitoring, safe credit reconciliation and documented rollback procedures are necessary to improve production reliability.

The postmortem focuses on improving systems and processes rather than assigning individual blame.