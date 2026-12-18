# Florence Care Match

**Problem.** Dana has finished intake with a fictional full-service respite agency and needs help comparing caregivers. Matching shows which roster entries fit her confirmed schedule and which need a follow-up.

```mermaid
flowchart TD
    A["Write or update care needs"] --> B{"Enough detail?"}
    B -->|No| C["Answer one question"]
    C --> B
    B -->|Yes| D["Review and save"]
    D --> E["Compare matches and open checks"]
```

```mermaid
flowchart TD
    U["React mobile web"] <-->|"JSON"| F["FastAPI"]
    F --> X["Bounded extraction and checks"]
    F <-->|"Confirmed criteria and sources"| S["SQLite"]
    F --> M["Ranker with fictional roster"]
```

**Development.** I scoped the matching phase from a fictional scenario informed by my WAYS care coordination experience. I used Codex to set up and build one working slice, starting with persistence and matching, then connected the mobile flow and ran a fictional replay and API checks. The default path uses a local parser. The optional Claude adapter is covered with mocked responses and requires a live credential check.

| Failure mode | Next step |
| --- | --- |
| Notes outside the tested vocabulary need clarification or correction. | Expand labeled examples and measure field recall and evidence validity. |
| A roster field can be old or missing. | Keep visible verification questions and add an agency confirmation and expiration process. |
| The roster lacks clinical or live shift data. | Design an authoritative handoff that verifies role and capability with the agency. |
| Single local profile and store are assessment-scale. | Add authenticated household isolation, retention controls and service monitoring. |
