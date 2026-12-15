# Curation workflow map: 4 tasks → steps → skills

Draft, 2026-12-14. Open this file in JupyterLab to see the diagram (Mermaid, rendered in Markdown).
**Boxes are verbs** (steps a curator or Claude performs); the second line of each box names the
**nouns** that support the step: skills (`skill-name`) and documentation parts (A–H, from
`GO-curation-docs-outline.md`).

Colour key: 🟦 task (entry point) · 🟩 covered by an existing skill/doc · 🟨 partial · 🟥 gap

## Flow chart

```mermaid
flowchart TD
    %% ---------- entry points ----------
    T1(["1. Make a new GO-CAM"]):::task
    T2(["2. Annotate a paper"]):::task
    T3(["3. Annotate a gene"]):::task
    T4(["4. QC: a GO-CAM, a gene, or a paper"]):::task

    %% ---------- gather ----------
    subgraph GATHER["Gather"]
        G1["Find papers<br/><i>pubmed-eutils · research</i>"]:::skill
        G2["Get the full text<br/><i>buried in annotate-function</i>"]:::partial
        G3["Triage a paper: what is annotatable?<br/><i>no doc</i>"]:::gap
        G4["Identify the gene products<br/><i>uniprot-database · amigo · A: subject IDs</i>"]:::skill
        G5["Retrieve existing annotations<br/><i>amigo · gene-review fetch</i>"]:::skill
    end

    %% ---------- interpret: the shared core ----------
    subgraph CORE["Interpret evidence — shared core, the guideline library"]
        I1["Turn each experiment into a claim<br/><i>C4 assay → evidence cheat-sheet: missing</i>"]:::gap
        I2["Choose aspect and GO term<br/><i>B1–B3 aspects · E topics · OLS</i>"]:::partial
        I3["Check the term is usable<br/><i>F2 do-not-annotate · taxon-constraint</i>"]:::partial
        I4["Choose the relation<br/><i>A: Relation</i>"]:::skill
        I5["Choose evidence code, with/from, reference<br/><i>C · gocam-best-practice Evidence ref</i>"]:::partial
        I6["Add extensions / context<br/><i>D: Annotation extensions</i>"]:::partial
        D1{"Term missing?"}
        N1["Request a new term<br/><i>go-ontology skills: editor side only</i>"]:::partial
        D2{"Causal links between<br/>activities known?"}
    end

    %% ---------- produce ----------
    subgraph PRODUCE["Produce"]
        P1["Build the model<br/><i>noctua · gocam-best-practice</i>"]:::skill
        P2["Propose standard annotations<br/><i>annotate-function report / CSV</i>"]:::partial
        P3["Enter annotations in a curation tool<br/><i>tool-agnostic guidance: missing</i>"]:::gap
        P4["Save / submit the GO-CAM<br/><i>save-to-drop-box</i>"]:::skill
    end

    %% ---------- QC ----------
    subgraph QC["Quality control"]
        Q0["Self-check before submitting<br/><i>F5 checklist: GO-CAM only</i>"]:::partial
        Q1["Review a GO-CAM<br/><i>gocam-review</i>"]:::skill
        Q2["Review a gene's annotations<br/><i>gene-review</i>"]:::skill
        Q3["Review a paper's annotations<br/><i>no skill</i>"]:::gap
        Q4["Check against annotation QC rules<br/><i>F1 GORULEs as curator guidance: missing</i>"]:::gap
        Q5["Check phylogenetic consistency<br/><i>paint-family-review — user-local</i>"]:::partial
    end

    %% ---------- task routes ----------
    T1 --> G1
    T1 --> G2
    T2 --> G2
    T3 --> G1
    T3 --> G5
    G1 --> G2
    G2 --> G3
    G3 --> G4
    G5 --> G4
    G4 --> I1

    I1 --> I2 --> I3 --> D1
    D1 -- yes --> N1
    D1 -- no --> I4 --> I5 --> I6 --> D2
    D2 -- "yes (or task 1)" --> P1
    D2 -- no --> P2
    P1 --> Q0
    P2 --> P3 --> Q0
    Q0 --> Q4
    Q0 --> P4

    T4 --> Q1
    T4 --> Q2
    T4 --> Q3
    Q2 -.-> Q5
    Q1 -. "re-judges with the same rules" .-> CORE
    Q2 -. "re-judges with the same rules" .-> CORE
    Q3 -. "re-judges with the same rules" .-> CORE

    classDef task fill:#d6e4f5,stroke:#3a6ea5,color:#000
    classDef skill fill:#cfe8cf,stroke:#3c7a3c,color:#000
    classDef partial fill:#fde9b6,stroke:#b8860b,color:#000
    classDef gap fill:#f6c6c6,stroke:#a33,color:#000
```

## Step × task matrix (where the overlaps are)

● = the task always uses the step · ○ = sometimes

| Step (verb) | 1 GO-CAM | 2 Paper | 3 Gene | 4 QC | Supported by | Status |
|---|:-:|:-:|:-:|:-:|---|---|
| Find papers | ○ | | ● | ○ | pubmed-eutils, research | 🟩 |
| Get the full text | ● | ● | ● | ○ | inside annotate-function only | 🟨 |
| Triage a paper | ○ | ● | ○ | | — | 🟥 |
| Identify gene products | ● | ● | ● | ● | uniprot-database, amigo, A | 🟩 |
| Retrieve existing annotations | ○ | ○ | ● | ● | amigo, gene-review | 🟩 |
| Experiment → claim | ● | ● | ● | ● | — (C4) | 🟥 |
| Choose aspect & term | ● | ● | ● | ● | B, E, OLS; GO-CAM refs | 🟨 |
| Check term usable | ● | ● | ● | ● | F2, taxon-constraint | 🟨 |
| Choose relation | ● | ● | ● | ● | A (done) | 🟩 |
| Evidence / with-from / reference | ● | ● | ● | ● | C, GO-CAM Evidence ref | 🟨 |
| Extensions / context | ● | ○ | ○ | ● | D | 🟨 |
| Request a new term | ○ | ○ | ○ | ○ | go-ontology skills (editor side) | 🟨 |
| GO-CAM or standard? | ● | ● | ○ | | GO-CAM README | 🟨 |
| Build model | ● | ○ | ○ | | noctua, gocam-best-practice | 🟩 |
| Propose standard annotations | | ● | ● | | annotate-function | 🟨 |
| Enter in a curation tool | ● | ● | ● | | — | 🟥 |
| Self-check | ● | ● | ● | | gocam-best-practice checklist | 🟨 |
| QC rules (GORULEs) | ○ | ● | ● | ● | — (F1) | 🟥 |
| Review GO-CAM / gene / paper | | | | ● | gocam-review, gene-review, — | 🟨 |
| Submit / save | ● | ● | ● | | save-to-drop-box (GO-CAM only) | 🟨 |

## What the map shows

### Overlaps
1. **The whole "Interpret" block is shared by all four tasks.** QC is the same judgement applied
   after the fact. This is the case for a single shared guideline library that every task skill reads.
   It is currently scattered over the gocam-best-practice references, the rules in annotate-function and
   the method of ai-gene-review.
2. **annotate-function and gene-review overlap heavily.** Both evaluate a gene's existing annotations
   against the literature. One proposes; the other judges and writes YAML. Decide whether they are
   two modes of one "gene" task or stay separate.
3. **gocam-best-practice (validation checklist) and gocam-review (checks.md)** encode the same rules
   twice: once for the builder, once for the reviewer.
4. **Getting the full text** is needed by every task but lives inside one skill.

### Gaps (🟥)
1. **Task 2, Annotate a paper, has no skill.** Triage, going figure by figure, and the output.
2. **Experiment → claim**: an assay → evidence code → aspect cheat-sheet (C4). It is used by every task.
3. **Review a paper's annotations** (task 4 for papers).
4. **GORULEs as curator guidance** (F1).
5. **Entering standard annotations** in a curation tool. This must stay tool-agnostic (see STYLE.md),
   so it is probably a short generic doc plus tool-specific skills kept separate.

### Partial (🟨) to complete
- Standard annotations have no "save" equivalent of save-to-drop-box.
- The self-check list exists for GO-CAM only.
- paint-family-review is only in the user's skills; candidate for a go-skills PR.

## Review status

- Last reviewed: YYYY-MM-DD
- Reviewed by: (name)
