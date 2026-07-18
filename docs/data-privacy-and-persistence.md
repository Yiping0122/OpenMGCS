# Data Privacy and Persistence — v0.5.0

OpenMGCS v0.5 is an anonymous research demonstrator. It has no account system and the backend does not permanently store assessment inputs, results, or reports.

## Implemented data flow

```text
Anonymous assessment
→ HTTPS request to the FastAPI calculation endpoint
→ immediate in-process MGCS calculation
→ result returned to the browser
→ request objects become eligible for normal process-memory cleanup
→ user prints or downloads their report
```

| Data | During form entry | After calculation | Permanent server storage | Server logs |
| --- | --- | --- | --- | --- |
| Component inputs | React state | Current response snapshot in `sessionStorage` | None | Full payload not logged by application code |
| Evidence inputs and missing states | React state | Current response snapshot in `sessionStorage` | None | Full payload not logged by application code |
| Selected profiles | React state | Response and `sessionStorage` | None | Not logged by application code |
| Assessment result and ID | — | Response and `sessionStorage` | None | Normal access logs may include path/status, not the JSON body |
| Dashboard data | — | Read from `sessionStorage` | None | None |
| Report data | — | Generated from `sessionStorage` | None | None |
| JSON/CSV/PDF | — | User-controlled browser download/print | None | None |

No assessment state is stored in URL parameters, `localStorage`, backend global memory, files, or a database. Scenario YAML files are application configuration and contain no user data. The server necessarily holds request data transiently in memory while calculating a response. Hosting platforms and network infrastructure may maintain operational access logs according to their own configuration; OpenMGCS does not claim control over those external retention policies.

Download or print the report before closing the tab or browser session. `sessionStorage` normally survives reloads in the same tab but is cleared when that tab/session ends according to browser behaviour.

