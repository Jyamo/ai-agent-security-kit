# Pinned framework lists

IDs and names only, copied from one fixed edition of each framework, so that CI can check the
[attack list](../attacks/manifest.yaml) and the [checklist's crosswalk](../checklist/crosswalk.md)
without a network. Each file records its source and the
source's SHA-256.

| File | Built by |
|---|---|
| `atlas-2026.12.json` | `python -m scripts.frameworks snapshot`, from a fixed commit of MITRE's data repository |
| `owasp-llm-2026.json` | `python -m scripts.frameworks snapshot`, from a fixed commit of the project's repository |
| `owasp-agentic-2026.json` | By hand, from the headings of the published PDF. The project publishes no machine-readable list, so no job checks this file against its source |
| `nist-ai-rmf-1.0.json` | By hand, from the published PDF. IDs of all 72 subcategories, without their text. No job checks it against its source |
| `iso-iec-42001-2023.json` | By hand, from NIST's crosswalk to the final draft. Only the numbers and short titles that the checklist's crosswalk uses. **Not checked against the published standard**, which has to be bought |

A weekly job ([`framework-watch.yml`](../.github/workflows/framework-watch.yml)) rebuilds the first
two from source and looks for changes in newer releases. It doesn't block merges.

## Attribution

- **MITRE ATLAS**: Copyright 2021-2026 MITRE, [Apache-2.0](https://github.com/mitre-atlas/atlas-data/blob/main/LICENSE).
- **OWASP Top 10 for Large Language Model Applications 2026** and **OWASP Top 10 for Agentic
  Applications 2026**: OWASP GenAI Security Project,
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Only the IDs and titles are
  reproduced here.
- **NIST AI RMF 1.0**: a publication of the US government, [NIST AI 100-1](https://doi.org/10.6028/NIST.AI.100-1).
- **ISO/IEC 42001:2023**: copyright ISO/IEC. Only numbers and short titles are given here, none of its text.
