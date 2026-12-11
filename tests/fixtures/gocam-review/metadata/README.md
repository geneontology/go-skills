# Pinned copies of the evidence metadata

Unmodified copies of the two files `gocam_qc.py` reads, so the tests run without network.
In use the script reads the current files, never these.

| File | From | Commit | Fetched |
|---|---|---|---|
| `eco-usage-constraints.yaml` | geneontology/go-site, `metadata/` (BSD-3-Clause) | 7fb9066 (2026-03-25) | 2026-12-10 |
| `gaf-eco-mapping-derived.txt` | evidenceontology/evidenceontology (CC0-1.0) | 7a1f3a3 (2026-05-15) | 2026-12-10 |

The go-site copy carries the entries reported in geneontology/go-site#2803; one test relies on that.
To update, replace a file with the upstream one and adjust the tests that name its contents.
