# Versioning and releases

The development version is `2026.12.29`. Use CalVer `YYYY.MM.DD[.N]` and
increment the optional final number for another version on the same day.
Keep the project manifest, lockfile, package version, citation, CodeMeta,
manuscript configuration and planned changelog entry in sync. Add
`date-released` to the citation when the release is published.

The previous citation for [v0.2.0](../releases/v0.2.0.md) recorded
`2026-08-05`. Its release notes and changelog entry retain their original dates.

Before release, regenerate derived docs, run tests, add release notes under
`docs/releases/`, and tag only with maintainer authorization. Never move or
delete tags or minted DOIs.
