# PALIMPSEST  /  Design review 0.1

**17 December 2026 · Archived R1 proposal · Approved for the first local build**

A partner reviewing Kaspi sees a drop of either eight or two basis points. Which calculation belongs in their research note? The proposed product shows what each filing said, reconstructs both calculations and states what the evidence leaves unresolved.

## Decision requested

Approve a private build of the first usable release (R1) under the rules and tests below. R1 covers two issuers, an end-to-end import and analysis path, an analyst review screen, dated replay, export and a documented evaluation. The first internal checkpoint is one Kaspi comparison from original documents through to a reproducible note. Broader features are sequenced as R2 and R3. Approval does not authorize a public deployment, GitHub changes, outreach, external model charges or submission of an application.

## Reading order

1. [constitution.md](constitution.md) sets the enduring rules.
2. [specification.md](specification.md) defines the problem, requirements and proposed answers to ambiguous cases. [acceptance.yaml](acceptance.yaml) is its machine-readable acceptance annex.
3. [evidence.md](evidence.md) records the primary documents, arithmetic and confidence limits behind the two examples.
4. [plan.md](plan.md) specifies interfaces, storage, failure handling and architectural choices.
5. [tasks.md](tasks.md) maps the release to ordered, reviewable units of work.

The [SDD workflow](https://specdriven.ai/) puts review before implementation. The first five phases are drafted. Every checkpoint still requires review. The sixth phase is on hold. No application code, executable tests, downloaded corpus or performance results are included. This independent project uses public filings. No investment firm commissioned the work or supplied internal workflows.

## How to amend

Name a requirement or case and the desired outcome. Update the specification, affected examples, acceptance annex, design and task links together. Preserve the previous approved version. If these files disagree, resolve the ambiguity in the specification before implementing the disputed behavior. The PDF is a review summary.
