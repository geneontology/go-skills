# go-skills

Agent skills for Gene Ontology curation, in the open
[Agent Skills](https://agentskills.io) `SKILL.md` format. Each skill can be installed by itself, with no repository checkout. Some are **front
doors** that set up the toolkit they depend on the first time they are used; others
are self-contained GO curation knowledge or thin wrappers over public APIs.

| Skill | Purpose | Toolkit it drives |
|---|---|---|
| [`gene-review`](skills/gene-review/) | Review a gene's GO annotations and write a validated review file | [ai4curation/ai-gene-review](https://github.com/ai4curation/ai-gene-review) |
| [`noctua`](skills/noctua/) | Read and edit GO-CAM models on the Noctua dev server through barista | [noctua-py](https://github.com/geneontology/noctua-py) `barista` CLI |
| [`gocam-review`](skills/gocam-review/) | Review an existing GO-CAM model (production or dev) read-only: structural QC, term checks, the validation checklist, a written report | Noctua download route, OLS4 API |
| [`save-to-drop-box`](skills/save-to-drop-box/) | Save a finished model to the drop box as a YAML + Turtle pair under its dev id | [go-cam-drop-box](https://github.com/geneontology/go-cam-drop-box) |
| [`annotate-function`](skills/annotate-function/) | Literature-grounded function annotation for named gene products | (self-contained) |
| [`annotation-review-ticket-close`](skills/annotation-review-ticket-close/) | Check whether a go-annotation "annotation review" ticket is done (term status in go-edit, Noctua, live mapping sources) and propose closing it; posts nothing without approval | `gh`, GOlr, barista, InterPro/UniProt/Reactome/HAMAP/Rfam APIs, `runoak` (ubergraph) |
| [`amigo`](skills/amigo/) | Look up existing annotations and bioentities in AmiGO/GOlr | AmiGO API |
| [`pubmed-eutils`](skills/pubmed-eutils/) | PubMed search and metadata via NCBI E-utilities | NCBI E-utilities |
| [`report`](skills/report/) | `/report`: record what a curator wants the operators to hear, tied to the turn it refers to; offer an issue when there is something to fix | `gh` for the optional issue |
| [`summary`](skills/summary/) | `/summary`: what this session did (model writes, GitHub writes, files, lookups), read from the transcript by the hub's `go-jupyter-session-summary` | go-jupyter's summary tool on the hub |
| [`uniprot-database`](skills/uniprot-database/) | UniProt REST: protein search, FASTA, ID mapping | UniProt REST API |
| [`gocam-best-practice`](skills/gocam-best-practice/) | GO-CAM annotation guidelines and reference material | (self-contained) |
| [`paint-family-review`](skills/paint-family-review/) | Review a PANTHER family for PAINT: propose node MF/BP/CC from experimental evidence on in-tree species, QC existing IBAs | PANTHER treeinfo API, QuickGO, UniProt REST |

## Install

Claude Code, for the current user, from any directory:

```bash
npx skills add geneontology/go-skills --skill gene-review -g -a claude-code
```

Then, in a session: `/gene-review DANRE fezf2`. Update later with `npx skills update`.

Other agents that read `SKILL.md` (Cursor, Codex, Gemini CLI, OpenCode, ...): replace
`-a claude-code` with the agent's identifier, or drop it to be asked.

On the GO AI hub the skills in this repo are delivered automatically; nothing to install.

## Layout

```
skills/
  <skill-name>/
    SKILL.md          # required: frontmatter + instructions
    scripts/          # optional: helpers the skill runs
    references/       # optional: docs the skill reads on demand
```

Skill names are lowercase with hyphens and must match their directory name. See the
[specification](https://agentskills.io/specification) for the frontmatter fields.

## Tests

CI runs on pull requests and pushes to `main`. It validates every skill with the
[Agent Skills reference parser and validator](https://agentskills.io/specification#validation),
allowing only the repository's `argument-hint` extension in addition to the spec
fields. It also enforces `metadata.version`, `metadata.source`, and the under-500-line
limit, checks shell syntax and skill discovery, and runs the bootstrap regression
tests in temporary homes with real Git repositories and stubbed `uv`/`just`.

CI uses uv to manage Python and the pinned test dependencies. Run the same checks
locally with:

```bash
uv run --python 3.12 --with-requirements tests/requirements.txt python -m unittest discover -s tests -v
```

The validator fixtures check that malformed YAML, duplicate or unknown fields,
invalid names, and other invalid skill metadata fail validation. The specification
does not restrict the Markdown body; these checks validate skill structure and
frontmatter, not the quality of the instructions.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md): file an issue with one of the forms (skill
correction, new skill proposal, documentation), or open a pull request from a fork,
in the browser or from a GO AI Hub session. On the hub, the skills in each
curator's `~/.claude/skills` are read-only links to this repository's `main`; a
merge reaches every curator within minutes.
Keep a `SKILL.md` under 500 lines; move detail into `references/`. Skills should
work from a fresh home directory with no credentials.
