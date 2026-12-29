# Verification — bond-moonraker

Run these checks from a clean checkout:

```bash
python -m pytest -q
```

| Surface | Verified by |
| --- | --- |
| Tests | `python -m pytest -q` |
| Manuscript sources | `PYTHONPATH=src python .github/scripts/check_manuscript.py` checks the listed sections with PyYAML and rejects placeholders left after substitution |
| Documentation | `docs/` pages and local links resolve |
| Versioning | version `2026.12.29` is consistent across metadata files |

## Expected results

Tests pass and the repository satisfies the required checks of
`docs/repository-standard.md`. Record exact command output when changing
results, figures, or manuscript claims.
