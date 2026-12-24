# Manuscript Status

- **Project:** bond-moonraker
- **Manuscript title:** Moonraker: DRAX — Special-Agent Mission Software
- **Location:** `docs/manuscript/` (canonical source). `output/manuscript/` holds token-resolved copies produced by `scripts/z_generate_manuscript_variables.py`; it is generated, never edited by hand.
- **Type:** Maintained film-package manuscript (9 section files: `00_abstract.md` … `07_scope_and_related_work.md`, `99_references.md`), plus `config.yaml`, `preamble.md`, `references.bib` and the `AGENTS.md` / `SYNTAX.md` sidecars.
- **Status file purpose:** Tracks publication-readiness of the content in this directory. The numbered sections are the maintained source; every metric in them is a `{{TOKEN}}` hydrated from `config.yaml` and `src/moonraker/manuscript_variables.py`, so no result is hand-authored.
- **Current revision:** tracked by git — run `git rev-parse HEAD` in the repository for the current commit (this file does not pin a SHA, which goes stale on every commit).
- **Publication decision / evidence boundary:** `config.yaml` `publication:` records the public repository (`https://github.com/docxology/bond-moonraker`) and the suite journal label, and states explicitly that there is no DOI or publication record. No venue or DOI is claimed here beyond that.
