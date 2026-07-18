# OpenMGCS v0.5.0 Release Notes

OpenMGCS v0.5.0 is the public research MVP for anonymous precast-concrete-panel reuse assessment.

## Highlights

- Stateless backend: inputs and reports are calculated immediately and not permanently stored by the OpenMGCS application server.
- Current-session Dashboard and comprehensive Report with print/Save as PDF, JSON, and CSV evidence export.
- Correct deferred-decision presentation when mandatory evidence is missing; Bayesian grade charts are omitted instead of showing zero probabilities.
- Percentage grade bars, dominant grade, probability margin, human-readable labels, deterministic explanations, and indicative confidence guidance.
- Auditable pipeline outcomes distinguish Completed, Completed with Warning, Skipped, Failed, and Limited.
- Responsive/print layouts, robust system fonts, Unicode indicator symbols, and Vercel direct-route rewrites.

## Deployment

- Backend: `https://openmgcs.onrender.com`
- API docs: `https://openmgcs.onrender.com/docs`
- Frontend: pending insertion of the confirmed Vercel production URL

The Render free service may take approximately one minute to wake after inactivity.

## Known limitations

All profiles, thresholds, priors, likelihoods, and confidence scores are research-demo defaults and are not certification criteria. Browser checks on live Safari, Chrome, mobile devices, Vercel direct refresh, and both online acceptance fixtures must be completed after deployment.
