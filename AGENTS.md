# Working agreements

One mobile-web workflow. Dana has completed approved intake with a fictional full-service respite agency and compares caregivers on that agency’s fictional roster. Keep real provider names, client information, addresses, referral numbers and credentials out of code, test data, and screenshots. No real communication, clinical advice, authorization, or bookings. Review source and provenance constraints before adding data.

Use the existing React/Vite → FastAPI → SQLite boundaries. Keep language interpretation separate from ranking and storage. Commit effective search changes only after explicit review. Clarify ambiguous requirements and preserve known conflicts and roster uncertainty. Keep the default reviewer run key-free and identify live and local tests separately.

Before changing an endpoint, maintain its frontend type and one meaningful API assertion. Verify with `python -m unittest discover -v`, `python -m evals.replay` and `npm --prefix frontend run build`. Run a browser happy path when available and record the actual environment and outcomes. Maintain README and keep the assessment write-up to one page. Explain product flow and architecture first. Deep code review belongs after the slice is demonstrable.

Protect the known working path and prefer small commits. Ask Shane before major scope changes or external actions such as publishing, spending, inviting or submitting.
