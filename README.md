# Albanian tax identifier claim audit

This tool compares selected documentation statements about Albania's NIPT/NUIS tax identifier with static Python call evidence. It does not execute the inspected project or establish ownership of an identifier. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m al_nipt_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to `validate` or `is_valid` in `stdnum.al.nipt` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended identifier. Review findings manually.

Example statements and finding identifiers:

```text
validate nipt number
no nipt validation
documented-al-nipt-validation-claim-false
documented-no-al-nipt-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

In python-stdnum 2.2, NIPT/NUIS is a ten-character Albanian tax number: a letter A–M, eight digits, and a final letter A–Z. The module checks length before format; the check-letter algorithm is unknown and no checksum is checked. Compaction removes spaces, uppercases, and removes a leading AL or (AL) prefix; hyphens and dots remain. The module exposes `validate`, `is_valid`, `compact` and `clean`, but not `format`, `calc_check_digit` or a public `checksum`. It exports `InvalidComponent` and `InvalidChecksum` without raising them. This scanner does not reimplement these rules.

Run tests with `python3 -m unittest discover`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
