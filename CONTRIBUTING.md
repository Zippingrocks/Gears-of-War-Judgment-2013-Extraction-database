# Contributing

Contributions should improve reproducibility, evidence quality, or extraction correctness.

## Workflow

1. Pick one platform and build scope.
2. Create or update a claim under `evidence/claims/`.
3. Put exploratory code under `research/`.
4. Add a synthetic or redistributable regression fixture.
5. Promote code to `src/` only after deterministic validation.
6. Update the relevant knowledge page and coverage state.
7. Run `python tools/validate_repository.py`.

## Pull-request requirements

- State the native package and object scope.
- Identify source hashes or external evidence records.
- Describe coordinate, endian, compression, and version assumptions.
- Report unsupported rows, references, and payloads.
- Include before/after coverage counts for scene reconstruction changes.
- Do not attach or commit proprietary assets.

