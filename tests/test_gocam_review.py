"""gocam-review: the fetch script's id handling (no network) and the QC script
on a fixture (a production model as served by Noctua on 2026-10-14), offline.
The evidence metadata is read from pinned copies of the two upstream files
(tests/fixtures/gocam-review/metadata/README.md)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/gocam-review"
FETCH = SKILL / "scripts/fetch_model.sh"
QC = SKILL / "scripts/gocam_qc.py"
FIX = ROOT / "tests/fixtures/gocam-review"
TTL = FIX / "ZFIN_ZDB-GENE-991207-22.ttl"
GPAD = FIX / "ZFIN_ZDB-GENE-991207-22.gpad"
META_DIR = FIX / "metadata"


class FetchIdTests(unittest.TestCase):
    def dry(self, *args):
        return subprocess.run(["bash", str(FETCH), *args, "--dry-run"], capture_output=True, text=True)

    def test_id_forms_resolve_to_the_same_model(self):
        forms = [
            "gomodel:ZFIN_ZDB-GENE-991207-22",
            "ZFIN_ZDB-GENE-991207-22",
            "http://noctua.geneontology.org/editor/graph/gomodel:ZFIN_ZDB-GENE-991207-22",
            "http://noctua.geneontology.org/workbench/noctua-form/?model_id=gomodel:ZFIN_ZDB-GENE-991207-22&x=1",
            "http://noctua.geneontology.org/download/gomodel:ZFIN_ZDB-GENE-991207-22/owl",
        ]
        for f in forms:
            r = self.dry(f)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("gomodel:ZFIN_ZDB-GENE-991207-22 from http://noctua.geneontology.org", r.stdout, f)

    def test_messy_browser_forms(self):
        for f in [
            "http://noctua.geneontology.org/workbench/noctua-form/?model_id=gomodel:5b91dbd100002057#summary",
            "http://noctua.geneontology.org/download/gomodel:5b91dbd100002057/owl?x=1",
            "http://noctua.geneontology.org/editor/graph/gomodel:5b91dbd100002057#",
            "gomodel:5b91dbd100002057/",
            "5b91dbd100002057//",
        ]:
            r = self.dry(f)
            self.assertEqual(r.returncode, 0, (f, r.stderr))
            self.assertIn("gomodel:5b91dbd100002057 from http://noctua.geneontology.org", r.stdout, f)

    def test_dev_environment(self):
        self.assertIn("http://noctua-dev.berkeleybop.org", self.dry("gomodel:5b91dbd100002057", "dev").stdout)
        self.assertIn("http://noctua-dev.berkeleybop.org", self.dry("gomodel:5b91dbd100002057", "--dev").stdout)
        # a dev URL names its own server, whatever else is said
        r = self.dry("http://noctua-dev.berkeleybop.org/editor/graph/gomodel:5b91dbd100002057", "production")
        self.assertIn("http://noctua-dev.berkeleybop.org", r.stdout)
        self.assertIn("using that rather than", r.stderr)

    def test_outdir_in_any_position(self):
        r = self.dry("gomodel:5b91dbd100002057", "/tmp/somewhere")
        self.assertIn("into /tmp/somewhere", r.stdout)
        r = self.dry("gomodel:5b91dbd100002057", "dev", "/tmp/elsewhere")
        self.assertIn("into /tmp/elsewhere", r.stdout)

    def test_bad_input(self):
        self.assertEqual(self.dry("not a model id!").returncode, 2)
        self.assertEqual(self.dry("../etc/passwd").returncode, 2)
        self.assertEqual(subprocess.run(["bash", str(FETCH)], capture_output=True).returncode, 2)


sys.path.insert(0, str(SKILL / "scripts"))
import gocam_qc  # noqa: E402  (rdflib comes from tests/requirements.txt)

PREFIXES = """
@prefix : <http://model.geneontology.org/T#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix dc: <http://purl.org/dc/elements/1.1/> .
@prefix lego: <http://geneontology.org/lego/> .
@prefix obo: <http://purl.obolibrary.org/obo/> .
@prefix m: <http://model.geneontology.org/T/> .
@prefix pav: <http://purl.org/pav/> .
<http://model.geneontology.org/T> a owl:Ontology ; dc:title "t" ; lego:modelstate "development" ; dc:contributor "https://orcid.org/0000-0000-0000-0000" ; pav:providedBy "http://geneontology.org" .
m:a a owl:NamedIndividual, obo:GO_0003674 .
m:b a owl:NamedIndividual, obo:GO_0003674 .
m:gp a owl:NamedIndividual, <http://identifiers.org/mgi/MGI:97490> .
m:ev a owl:NamedIndividual, obo:ECO_0000314 ; dc:source "PMID:1" .
m:a obo:RO_0002333 m:gp .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:RO_0002333 ; owl:annotatedTarget m:gp ; lego:evidence m:ev ] .
"""


META = gocam_qc.Metadata([META_DIR], offline=True)


def analyse(ttl: str, sparql=True, meta=META):
    g = gocam_qc.Graph(); g.parse(data=ttl, format="turtle")
    f = gocam_qc.Findings()
    out = gocam_qc.analyse(g, gocam_qc.Terms(offline=True), f, FIX / "sparql" if sparql else None, meta)
    return out, f


class CurieTests(unittest.TestCase):
    def test_forms(self):
        c = gocam_qc.curie
        self.assertEqual(c("http://identifiers.org/zfin/ZDB-GENE-991207-22"), "ZFIN:ZDB-GENE-991207-22")
        self.assertEqual(c("http://identifiers.org/uniprot/P12345"), "UniProtKB:P12345")
        self.assertEqual(c("http://identifiers.org/mgi/MGI:97490"), "MGI:MGI:97490")   # GO writes MGI ids doubled
        self.assertEqual(c("http://purl.obolibrary.org/obo/GO_0003674"), "GO:0003674")
        self.assertEqual(c("http://purl.obolibrary.org/obo/RO_0002333"), "RO:0002333")
        self.assertEqual(c("http://model.geneontology.org/X/abc"), "X/abc")


class SyntheticModelTests(unittest.TestCase):
    def errors(self, f):
        return [x["message"] for x in f.by("error")]

    def test_clean_edge_with_evidence(self):
        ttl = PREFIXES + """
m:a obo:RO_0002629 m:b .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:RO_0002629 ; owl:annotatedTarget m:b ; lego:evidence m:ev ] .
"""
        out, f = analyse(ttl)
        self.assertEqual(out["activity_count"], 2)
        self.assertEqual(len(out["causal_edges"]), 1)
        self.assertEqual(out["causal_edges"][0]["p_label"], "directly positively regulates")
        self.assertEqual(self.errors(f), [])
        self.assertIn("enabled_by", " ".join(x["message"] for x in f.by("warning")))  # b has no enabler

    def test_disconnected_individual_is_an_error_natively_and_by_query(self):
        ttl = PREFIXES + "m:lonely a owl:NamedIndividual, obo:GO_0005634 .\n"
        out, f = analyse(ttl)
        msgs = self.errors(f)
        native = [m for m in msgs if "connected to nothing" in m]
        self.assertEqual(len(native), 2, msgs)   # lonely and b (no edge); the query says the same
        self.assertTrue(any("check-disconnected-individuals.rq: 2 row" in m for m in msgs), msgs)

    def test_multiply_reified_edge_is_an_error_natively_and_by_query(self):
        ttl = PREFIXES + """
m:a obo:RO_0002629 m:b .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:RO_0002629 ; owl:annotatedTarget m:b ; lego:evidence m:ev ] .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:RO_0002629 ; owl:annotatedTarget m:b ; dc:date "2020-01-01" ] .
"""
        out, f = analyse(ttl)
        msgs = self.errors(f)
        self.assertTrue(any("reified 2 times" in m for m in msgs), msgs)
        self.assertTrue(any("check-multiply-reified-edges.rq" in m and "row" in m for m in msgs), msgs)

    def test_axiom_only_edge_counts_and_is_not_disconnected(self):
        ttl = PREFIXES + """
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:RO_0002629 ; owl:annotatedTarget m:b ; lego:evidence m:ev ] .
"""
        out, f = analyse(ttl)
        self.assertEqual(len(out["causal_edges"]), 1)
        self.assertFalse(any("connected to nothing" in m for m in self.errors(f)), self.errors(f))
        self.assertTrue(any("reified but not asserted" in x["message"] for x in f.by("info")))

    def test_obsolete_relation_and_two_enablers(self):
        ttl = PREFIXES + """
m:gp2 a owl:NamedIndividual, <http://identifiers.org/uniprot/P12345> .
m:a obo:RO_0002333 m:gp2 .
m:a obo:RO_0002406 m:b .
"""
        out, f = analyse(ttl, sparql=False)
        self.assertTrue(any("RO:0002406" in m and "obsolete" in m for m in self.errors(f)))
        self.assertEqual(len(out["activities"][0]["enabled_by"]) + len(out["activities"][1]["enabled_by"]), 2)
        self.assertTrue(any("2 enablers" in x["message"] for x in f.by("info")))
        self.assertTrue(any("queries not run" in x["message"] for x in f.by("info")))


class EvidenceRuleTests(unittest.TestCase):
    """The with/from, reference and recipe rules the curators' dump flagged."""

    def findings(self, ttl, sev=None):
        out, f = analyse(ttl, sparql=False)
        return [x["message"] for x in f.items if sev is None or x["severity"] == sev]

    def test_with_required_and_forbidden(self):
        ttl = PREFIXES + """
m:ev2 a owl:NamedIndividual, obo:ECO_0000305 ; dc:source "PMID:2" .
m:ev3 a owl:NamedIndividual, obo:ECO_0000314 ; dc:source "PMID:3" ; lego:evidence-with "UniProtKB:P1" .
m:a obo:RO_0002629 m:b .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:RO_0002629 ; owl:annotatedTarget m:b ; lego:evidence m:ev2 , m:ev3 ] .
"""
        w = " | ".join(self.findings(ttl, "warning"))
        self.assertIn("IC with no with/from", w)
        self.assertIn("IDA and carries with/from", w)

    def test_circular_with_and_recipe_and_reference_form(self):
        ttl = PREFIXES + """
m:bp a owl:NamedIndividual, obo:GO_0007155 .
m:evc a owl:NamedIndividual, obo:ECO_0000305 ; dc:source "PMID:4" ; lego:evidence-with "GO:0007155" .
m:evr a owl:NamedIndividual, obo:ECO_0000314 ; dc:source "GO_REF:0000024" .
m:evm a owl:NamedIndividual, obo:ECO_0000315 ; dc:source "pmid 12345" .
m:a obo:BFO_0000050 m:bp .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:BFO_0000050 ; owl:annotatedTarget m:bp ; lego:evidence m:evc , m:evr , m:evm ] .
"""
        msgs = " | ".join(self.findings(ttl))
        self.assertIn("circular with/from", msgs)
        self.assertIn("recipe mismatch", msgs)
        self.assertIn("not in a recognised form", msgs)

    def test_species_mismatch_and_taxon(self):
        ttl = PREFIXES.replace('pav:providedBy "http://geneontology.org" .', 'pav:providedBy "http://geneontology.org" ; <https://w3id.org/biolink/vocab/in_taxon> obo:NCBITaxon_9606 .')
        msgs = " | ".join(self.findings(ttl))
        self.assertIn("MGI:MGI:97490 (MGI) implies NCBITaxon:10090", msgs)
        self.assertNotIn("model has no taxon", msgs)
        self.assertIn("model has no taxon", " | ".join(self.findings(PREFIXES)))

    def test_facts_only_strips_handles(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.ttl"; p.write_text(PREFIXES + "m:a obo:RO_0002629 m:b .\n")
            r = subprocess.run([sys.executable, str(QC), str(p), "--offline", "--facts-only"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("GO:0003674 --directly positively regulates--> GO:0003674 ::", r.stdout)
            self.assertNotIn("m:a", r.stdout)


def evidence_on(subject: str, *evidence: str) -> str:
    """A part-of fact from an activity to a process, carrying the given evidence individuals."""
    return ("m:bp a owl:NamedIndividual, obo:GO_0007155 .\n"
            f"{subject} obo:BFO_0000050 m:bp .\n"
            f"[ a owl:Axiom ; owl:annotatedSource {subject} ; owl:annotatedProperty obo:BFO_0000050 ; "
            f"owl:annotatedTarget m:bp ; lego:evidence {' , '.join(evidence)} ] .\n")


class EvidenceMetadataTests(unittest.TestCase):
    """Codes from ECO's mapping, with/from and reference rules from go-site's constraints."""

    def msgs(self, ttl, sev=None, meta=META):
        out, f = analyse(ttl, sparql=False, meta=meta)
        return [x["message"] for x in f.items if sev is None or x["severity"] == sev]

    def test_an_eco_class_below_a_default_takes_its_code_and_rule(self):
        ttl = PREFIXES + 'm:e1 a owl:NamedIndividual, obo:ECO_0007719 ; dc:source "PMID:2" ; lego:evidence-with "UniProtKB:P1" .\n' + evidence_on("m:a", "m:e1")
        out, f = analyse(ttl, sparql=False)
        self.assertTrue(any("IDA PMID:2" in line for fl in out["facts"] for line in fl["evidence"]), out["facts"])
        self.assertTrue(any("IDA and carries with/from" in x["message"] for x in f.by("warning")))

    def test_with_presence_levels(self):
        ttl = PREFIXES + """
m:hgi a owl:NamedIndividual, obo:ECO_0007003 ; dc:source "PMID:2" .
m:ism a owl:NamedIndividual, obo:ECO_0000255 ; dc:source "GO_REF:0000030" .
m:hda a owl:NamedIndividual, obo:ECO_0007005 ; dc:source "PMID:3" ; lego:evidence-with "UniProtKB:P1" .
m:imp a owl:NamedIndividual, obo:ECO_0000315 ; dc:source "PMID:4" .
""" + evidence_on("m:a", "m:hgi", "m:ism", "m:hda", "m:imp")
        w = " | ".join(self.msgs(ttl, "warning"))
        self.assertIn("HGI with no with/from", w)                      # mandatory
        self.assertIn("HDA and carries with/from", w)                  # disallowed
        self.assertNotIn("ISM", w); self.assertNotIn("IMP", w)         # recommended, optional
        self.assertIn("ISM with no with/from value (recommended for ISM)", " | ".join(self.msgs(ttl, "note")))

    def test_ipi_needs_a_with_unless_the_enabler_is_a_complex(self):
        ipi = 'a owl:NamedIndividual, obo:ECO_0000353 ; dc:source "PMID:2" .\n'
        gene = PREFIXES + "m:e1 " + ipi + evidence_on("m:a", "m:e1")
        self.assertIn("IPI with no with/from", " | ".join(self.msgs(gene, "warning")))
        cx = PREFIXES + ("m:cx a owl:NamedIndividual, <http://identifiers.org/complexportal/CPX-1> .\n"
                         "m:b obo:RO_0002333 m:cx .\nm:e1 " + ipi + evidence_on("m:b", "m:e1"))
        self.assertNotIn("IPI", " | ".join(self.msgs(cx)))
        none = PREFIXES + "m:e1 " + ipi + evidence_on("m:b", "m:e1")      # b has no enabler: the condition cannot be evaluated
        self.assertIn("db_object_type eq 'complex'", " | ".join(self.msgs(none, "info")))
        self.assertNotIn("IPI with no with/from", " | ".join(self.msgs(none)))

    def test_ikr_needs_a_with_only_on_a_go_ref(self):
        ttl = PREFIXES + """
m:k1 a owl:NamedIndividual, obo:ECO_0000320 ; dc:source "GO_REF:0000033" .
m:k2 a owl:NamedIndividual, obo:ECO_0000320 ; dc:source "PMID:2" .
""" + evidence_on("m:a", "m:k1", "m:k2")
        w = self.msgs(ttl, "warning")
        self.assertEqual(len([m for m in w if "IKR with no with/from" in m]), 1, w)
        self.assertTrue(any("evidence k1 is IKR" in m for m in w), w)

    def test_references_a_code_allows(self):
        ttl = PREFIXES + """
m:ic a owl:NamedIndividual, obo:ECO_0000305 ; dc:source "GO_REF:0000024" ; lego:evidence-with "GO:0005634" .
m:isa a owl:NamedIndividual, obo:ECO_0000247 ; dc:source "GO_REF:0000024" ; lego:evidence-with "UniProtKB:P1" .
m:nd a owl:NamedIndividual, obo:ECO_0000307 ; dc:source "PMID:2" .
m:doi a owl:NamedIndividual, obo:ECO_0000315 ; dc:source "DOI:10.1/x" .
""" + evidence_on("m:a", "m:ic", "m:isa", "m:nd", "m:doi")
        mism = [m for m in self.msgs(ttl) if "recipe mismatch" in m]
        self.assertEqual(len(mism), 2, mism)
        self.assertTrue(any("evidence isa: GO_REF:0000024 is not a reference GO allows for ISA" in m for m in mism), mism)
        self.assertTrue(any("evidence nd: PMID:2 is not a reference GO allows for ND" in m for m in mism), mism)

    def test_an_eco_class_with_its_own_entry_takes_that_rule_not_its_codes_default(self):
        # ECO:0005610 is ISS with its own entry (GO_REF:0000114 only); the default ISS entry allows a PMID.
        ttl = PREFIXES + """
m:own a owl:NamedIndividual, obo:ECO_0005610 ; dc:source "PMID:2" ; lego:evidence-with "UniProtKB:P1" .
m:def a owl:NamedIndividual, obo:ECO_0000250 ; dc:source "PMID:2" ; lego:evidence-with "UniProtKB:P1" .
""" + evidence_on("m:a", "m:own", "m:def")
        mism = [m for m in self.msgs(ttl) if "recipe mismatch" in m]
        self.assertEqual(len(mism), 1, mism)
        self.assertIn("evidence own: PMID:2 is not a reference GO allows for ISS (allowed: GO_REF:0000114$", mism[0])

    def test_disagreements_between_the_two_files_are_reported(self):
        # Present in the pinned go-site copy (geneontology/go-site#2803).
        self.assertTrue(any("ECO:0005544" in p and "IS0" in p and "ISO" in p for p in META.problems), META.problems)
        self.assertEqual(META.code("ECO:0005544"), "ISO")

    def test_without_metadata_the_checks_are_reported_as_not_done(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"XDG_CACHE_HOME": d}):
            meta = gocam_qc.Metadata([], offline=True)
        self.assertEqual(meta.eco_code, {}); self.assertEqual(meta.rules, {})
        ttl = PREFIXES + 'm:e1 a owl:NamedIndividual, obo:ECO_0000305 ; dc:source "PMID:2" .\n' + evidence_on("m:a", "m:e1")
        out, f = analyse(ttl, sparql=False, meta=meta)
        self.assertTrue(any("could not be read" in x["message"] and "NOT checked" in x["message"] for x in f.by("warning")))
        self.assertFalse(any("with no with/from" in x["message"] for x in f.items))
        self.assertEqual([s["origin"] for s in out["metadata"]["sources"]], [None, None])

    def test_a_fetch_is_cached_and_a_failed_fetch_uses_the_cache(self):
        by_url = {url: (META_DIR / name).read_text() for name, url in gocam_qc.META_FILES.values()}
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"XDG_CACHE_HOME": d}):
            with mock.patch.object(gocam_qc, "fetch_text", side_effect=by_url.__getitem__) as fetch:
                first = gocam_qc.Metadata([], offline=False)
                again = gocam_qc.Metadata([], offline=False)          # within the hour: no second fetch
                self.assertEqual(fetch.call_count, 2)
            self.assertEqual(first.code("ECO:0007719"), "IDA")
            self.assertEqual([s["origin"] for s in first.sources], [url for _, url in gocam_qc.META_FILES.values()])
            self.assertTrue(all("fetched" in s["origin"] for s in again.sources), again.sources)
            cache = Path(d) / "gocam-review" / "metadata"
            for name, _ in gocam_qc.META_FILES.values():
                os.utime(cache / name, (0, 0))
            with mock.patch.object(gocam_qc, "fetch_text", side_effect=OSError("no network")):
                stale = gocam_qc.Metadata([], offline=False)
            self.assertEqual(stale.rules.keys(), first.rules.keys())
            self.assertTrue(all("not refreshed" in s["origin"] for s in stale.sources), stale.sources)
            self.assertTrue(any("no network" in p for p in stale.problems), stale.problems)

    def test_a_file_that_is_not_the_expected_one_is_passed_over_and_never_cached(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as c, mock.patch.dict(os.environ, {"XDG_CACHE_HOME": c}):
            (Path(d) / "eco-usage-constraints.yaml").write_text("eco_usage_constraints: nothing here\n")
            meta = gocam_qc.Metadata([Path(d), META_DIR], offline=True)
            self.assertEqual(meta.rules.keys(), META.rules.keys())
            self.assertTrue(any(d in p and "eco_usage_constraints" in p for p in meta.problems), meta.problems)
            with mock.patch.object(gocam_qc, "fetch_text", return_value="<html>not the file</html>"):
                bad = gocam_qc.Metadata([], offline=False)
            self.assertEqual(bad.eco_code, {}); self.assertEqual(bad.rules, {})
            self.assertFalse((Path(c) / "gocam-review" / "metadata").exists())

    def test_the_mapping_is_read_in_either_column_order(self):
        rows = [f"ECO:{i:07d}\tIDA\t" for i in range(1, 101)] + [f"I{chr(65 + i)}A\tECO:{900 + i:07d}\tDefault" for i in range(10)]
        (eco_code, default_eco), problems = gocam_qc.parse_eco_mapping("# header\n" + "\n".join(rows) + "\nnot a row\n")
        self.assertEqual(eco_code["ECO:0000001"], "IDA")
        self.assertEqual(default_eco["IAA"], "ECO:0000900")
        self.assertEqual(len(problems), 1)

    def test_rules_option_prints_the_rules(self):
        def rules(*args):
            return subprocess.run([sys.executable, str(QC), "--rules", *args, "--offline", "--metadata-dir", str(META_DIR)],
                                  capture_output=True, text=True)
        one = rules("ipi")
        self.assertEqual(one.returncode, 0, one.stderr)
        self.assertIn("IPI  ECO:0000353 (default for IPI)", one.stdout)
        self.assertIn("optional when db_object_type eq 'complex', otherwise mandatory", one.stdout)
        self.assertNotIn("ECO:0000314", one.stdout)
        every = rules()
        self.assertIn("IBD  ECO:0000319 (default for IBD)", every.stdout)
        self.assertIn("references: GO_REF:0000033$", every.stdout)


class OnlineLikeTerms(gocam_qc.Terms):
    """A stand-in for OLS: namespaces and an obsolete term, without network."""

    def __init__(self):
        super().__init__(offline=True)
        self.offline = False

    def lookup(self, term):
        table = {"GO:0003674": ("molecular_function", None, False), "GO:0005634": ("nucleus", "cellular_component", False),
                 "GO:0007155": ("cell adhesion", "biological_process", False), "GO:0004672": ("protein kinase activity", "molecular_function", False),
                 "GO:0000001": ("old term", "biological_process", True)}
        if term in table:
            label, ns, obs = table[term]
            return {"id": term, "label": label, "namespace": ns, "obsolete": obs, "subsets": ["gocheck_do_not_annotate"] if term == "GO:0007155" else [], "found": True}
        return {"id": term, "label": None, "namespace": None, "obsolete": None, "subsets": [], "found": False}

    def save(self):
        pass


def analyse_online_like(ttl):
    g = gocam_qc.Graph(); g.parse(data=ttl, format="turtle")
    f = gocam_qc.Findings()
    out = gocam_qc.analyse(g, OnlineLikeTerms(), f, None, META)
    return out, f


class FlagCoverageTests(unittest.TestCase):
    def msgs(self, f, sev=None):
        return [x["message"] for x in f.items if sev is None or x["severity"] == sev]

    def test_no_evidence_on_context_edge_and_relation_outside_the_table(self):
        # RO:0002264 (acts upstream of or within) is not a relation the VPE allows, so it is not in REL:
        # the edge is still reported by CURIE, and the relation itself is noted as unknown.
        ttl = PREFIXES + "m:bp a owl:NamedIndividual, obo:GO_0007155 .\nm:a obo:BFO_0000050 m:bp .\nm:gp obo:RO_0002264 m:bp .\n"
        out, f = analyse(ttl, sparql=False)
        errs = " | ".join(self.msgs(f, "error"))
        self.assertIn("part of", errs); self.assertIn("has no evidence", errs)
        self.assertIn("gp RO:0002264 bp has no evidence", errs)
        self.assertNotIn("acts upstream of or within", errs)
        self.assertTrue(any("RO:0002264 is not in this script's table" in m for m in self.msgs(f, "info")))

    def test_duplicate_evidence_line(self):
        ttl = PREFIXES + """
m:ev2 a owl:NamedIndividual, obo:ECO_0000314 ; dc:source "PMID:1" .
m:a obo:RO_0002629 m:b .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:RO_0002629 ; owl:annotatedTarget m:b ; lego:evidence m:ev , m:ev2 ] .
"""
        out, f = analyse(ttl, sparql=False)
        self.assertTrue(any("same evidence line more than once" in m for m in self.msgs(f, "minor")))

    def test_circular_with_on_the_enabler_and_comma_separated_with(self):
        ttl = PREFIXES + """
m:evs a owl:NamedIndividual, obo:ECO_0000250 ; dc:source "GO_REF:0000024" ; lego:evidence-with "UniProtKB:Q9,MGI:MGI:97490" .
m:a obo:RO_0002629 m:b .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:RO_0002629 ; owl:annotatedTarget m:b ; lego:evidence m:evs ] .
"""
        out, f = analyse(ttl, sparql=False)
        self.assertTrue(any("circular with/from" in m and "MGI:MGI:97490" in m for m in self.msgs(f)))
        self.assertIn("UniProtKB:Q9", out["with_values"])   # split, not one literal

    def test_iba_without_goref_and_single_activity(self):
        ttl = PREFIXES.replace("m:b a owl:NamedIndividual, obo:GO_0003674 .\n", "") + """
m:evb a owl:NamedIndividual, obo:ECO_0000318 ; dc:source "PMID:9" .
m:bp a owl:NamedIndividual, obo:GO_0007155 .
m:a obo:BFO_0000050 m:bp .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:BFO_0000050 ; owl:annotatedTarget m:bp ; lego:evidence m:evb ] .
"""
        out, f = analyse(ttl, sparql=False)
        w = " | ".join(self.msgs(f, "warning"))
        self.assertIn("PMID:9 is not a reference GO allows for IBA", w)
        self.assertIn("single-activity model", w)

    def test_title_and_comment_notes(self):
        ttl = PREFIXES.replace('dc:title "t"', 'dc:title "' + "x" * 130 + '" ; <http://www.w3.org/2000/01/rdf-schema#comment> "reviewer: please check Fig 3"')
        out, f = analyse(ttl, sparql=False)
        n = " | ".join(self.msgs(f, "note"))
        self.assertIn("130 characters", n); self.assertIn("model comment to read", n)

    def test_online_like_obsolete_subset_iep_and_mf_without_enabler(self):
        ttl = PREFIXES + """
m:k a owl:NamedIndividual, obo:GO_0004672 .
m:old a owl:NamedIndividual, obo:GO_0000001 .
m:cc a owl:NamedIndividual, obo:GO_0005634 .
m:bp a owl:NamedIndividual, obo:GO_0007155 .
m:eve a owl:NamedIndividual, obo:ECO_0000270 ; dc:source "PMID:5" .
m:a obo:BFO_0000066 m:cc .
m:a obo:BFO_0000050 m:bp .
m:k obo:BFO_0000050 m:old .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:BFO_0000066 ; owl:annotatedTarget m:cc ; lego:evidence m:eve ] .
[ a owl:Axiom ; owl:annotatedSource m:a ; owl:annotatedProperty obo:BFO_0000050 ; owl:annotatedTarget m:bp ; lego:evidence m:ev ] .
[ a owl:Axiom ; owl:annotatedSource m:k ; owl:annotatedProperty obo:BFO_0000050 ; owl:annotatedTarget m:old ; lego:evidence m:ev ] .
"""
        out, f = analyse_online_like(ttl)
        all_ = " | ".join(self.msgs(f))
        self.assertIn("GO:0000001 (old term) is obsolete", all_)
        self.assertIn("GO:0007155 (cell adhesion) is in gocheck_do_not_annotate", all_)
        self.assertIn("IEP on", all_); self.assertIn("cellular component", all_)
        self.assertTrue(any("activity k (GO:0004672) has no enabled_by" in m for m in self.msgs(f, "warning")), all_)  # found by MF namespace, not by enabler
        self.assertEqual(out["activity_count"], 3)


class SuppliedFileTests(unittest.TestCase):
    def test_a_turtle_file_is_copied_under_a_stamped_name(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run(["bash", str(FETCH), str(TTL), d], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("supplied file", r.stdout)
            self.assertTrue(list(Path(d).glob("supplied-*-ZFIN_ZDB-GENE-991207-22.ttl")))

    def test_a_non_turtle_file_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.txt"; p.write_text("Ontology(<x>)")
            r = subprocess.run(["bash", str(FETCH), str(p), d], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("does not look like Turtle", r.stderr)


class QcTests(unittest.TestCase):
    def run_qc(self, *args):
        return subprocess.run([sys.executable, str(QC), *args], capture_output=True, text=True)

    def test_offline_report_on_a_production_model(self):
        with tempfile.TemporaryDirectory() as d:
            js = Path(d) / "qc.json"; md = Path(d) / "qc.md"
            r = self.run_qc(str(TTL), "--gpad", str(GPAD), "--offline", "--sparql-dir", str(FIX / "sparql"),
                            "--metadata-dir", str(META_DIR), "--json", str(js), "--markdown", str(md))
            self.assertEqual(r.returncode, 0, r.stderr)
            out = json.loads(js.read_text())
            self.assertEqual(out["model"]["id"], "ZFIN_ZDB-GENE-991207-22")
            self.assertEqual(out["model"]["state"], "production")
            self.assertEqual(out["individual_count"], 42)
            self.assertEqual(out["activity_count"], 5)
            self.assertEqual(out["fact_count"], 16)
            self.assertEqual(out["evidence_count"], 16)
            self.assertEqual(out["causal_edges"], [])
            self.assertEqual(out["gpad"]["rows"], 10)
            self.assertEqual(out["gpad"]["model_states"], ["production"])
            sev = [f["severity"] for f in out["findings"]]
            self.assertNotIn("error", sev, out["findings"])
            msgs = " ".join(f["message"] for f in out["findings"])
            self.assertIn("no causal edge between activities", msgs)
            self.assertIn("check-disconnected-individuals.rq: clean", msgs)
            self.assertIn("check-multiply-reified-edges.rq: clean", msgs)
            self.assertIn("offline", msgs)
            text = md.read_text()
            self.assertIn("ZFIN:ZDB-GENE-991207-22", text)   # the enabler as a CURIE, not an identifiers.org IRI
            self.assertIn("read-only", text)
            self.assertIn("## Evidence metadata", text)
            self.assertEqual([s["file"] for s in out["metadata"]["sources"]],
                             ["gaf-eco-mapping-derived.txt", "eco-usage-constraints.yaml"])
            self.assertTrue(all(str(META_DIR) in s["origin"] for s in out["metadata"]["sources"]))

    def test_not_turtle(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.ttl"; p.write_text("<html>not a model</html>")
            self.assertEqual(self.run_qc(str(p), "--offline").returncode, 2)
        self.assertEqual(self.run_qc("/nonexistent.ttl").returncode, 2)


if __name__ == "__main__":
    unittest.main()
