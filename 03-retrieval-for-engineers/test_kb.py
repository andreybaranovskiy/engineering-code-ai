"""Tests for the knowledge base and the citation checker.  python -m unittest -v"""
import unittest

import cite_check as cc
import kb


class Chunking(unittest.TestCase):
    def test_clause_chunks_carry_their_address(self):
        cs = kb.chunk_clauses(kb.CORPUS / "docs" / "NQT-ELV-SPC-001_RevC.txt")
        c = next(c for c in cs if c.clause == "5.2")
        self.assertEqual((c.doc, c.rev, c.heading), ("NQT-ELV-SPC-001", "C", "Recording retention"))
        self.assertIn("90 days", c.text)

    def test_tokens_keep_engineering_terms_whole(self):
        t = kb.tokens("PTZ cameras to IEEE 802.3bt, Cat 6A U/FTP")
        for want in ("802.3bt", "6a", "u/ftp", "ftp"):
            self.assertIn(want, t)


class RegisterAwareness(unittest.TestCase):
    def setUp(self):
        self.reg = kb.Register()
        self.chunks = kb.build("clauses", self.reg)

    def test_superseded_and_uncontrolled_are_dropped(self):
        self.assertFalse([c for c in self.chunks if c.doc == "NQT-ELV-SPC-001" and c.rev == "B"])
        self.assertFalse([c for c in self.chunks if c.file.startswith("site-copies")])

    def test_site_copy_is_uncontrolled(self):
        cs = kb.chunk_clauses(kb.CORPUS / "site-copies" / "Structured cabling spec.txt")
        self.assertEqual(self.reg.status(cs[0]), "Uncontrolled")

    def test_amendment_is_attached_to_its_clause(self):
        c = next(c for c in self.chunks if (c.doc, c.clause) == ("NQT-NET-SPC-020", "5.1"))
        self.assertEqual(c.amended_by, ["NQT-TQ-017"])
        self.assertIn("60 minutes", c.text)

    def test_rejected_tq_amends_nothing(self):
        c = next(c for c in self.chunks if (c.doc, c.clause) == ("NQT-ELV-SPC-003", "4.1"))
        self.assertEqual(c.amended_by, [])

    def test_retrieval_puts_current_revision_first(self):
        r = kb.Retriever(self.chunks, "hybrid", kb.load_glossary(), lookup=True)
        top = r.search("How long do we have to keep CCTV footage?", 1)[0]
        self.assertEqual((top.doc, top.rev, top.clause), ("NQT-ELV-SPC-001", "C", "5.2"))

    def test_clause_reference_is_looked_up(self):
        r = kb.Retriever(self.chunks, "hybrid", kb.load_glossary(), lookup=True)
        top = r.search("What does clause 5.3 of the structured cabling specification require?", 1)[0]
        self.assertEqual((top.doc, top.clause), ("NQT-ELV-SPC-003", "5.3"))


class CitationChecker(unittest.TestCase):
    lib = cc.Library()

    def codes(self, answer, doc, rev, clause, quote):
        return [c for c, _ in cc.check({"answer": answer, "citations": [
            {"doc": doc, "rev": rev, "clause": clause, "quote": quote}]}, self.lib)]

    def test_good_answer_passes(self):
        self.assertEqual(self.codes("At least 90 days.", "NQT-ELV-SPC-001", "C", "5.2",
                                    "Recordings from all cameras shall be retained for not less than 90 days"), [])

    def test_superseded_revision(self):
        self.assertIn("C2", self.codes("31 days.", "NQT-ELV-SPC-001", "B", "5.2", "not less than 31 days"))

    def test_unknown_revision(self):
        self.assertIn("C1", self.codes("90 days.", "NQT-ELV-SPC-001", "D", "5.2", "90 days"))

    def test_clause_that_does_not_exist(self):
        self.assertIn("C3", self.codes("90 days.", "NQT-ELV-SPC-001", "C", "5.7", "90 days"))

    def test_paraphrased_quote(self):
        self.assertIn("C4", self.codes("90 days.", "NQT-ELV-SPC-001", "C", "5.2", "Footage is kept for 90 days"))

    def test_number_not_in_cited_clause(self):
        self.assertIn("C5", self.codes("At least 60 days.", "NQT-ELV-SPC-001", "C", "5.2", "not less than 90 days"))

    def test_uncited_amendment(self):
        self.assertIn("C6", self.codes("30 minutes.", "NQT-NET-SPC-020", "A", "5.1",
                                       "UPS autonomy shall be 30 minutes at full load in each IDF"))

    def test_quote_from_amendment_is_accepted(self):
        self.assertNotIn("C4", self.codes("60 minutes.", "NQT-NET-SPC-020", "A", "5.1",
                                          "UPS autonomy in each IDF shall be 60 minutes at full load"))

    def test_uncited_claim(self):
        self.assertEqual([c for c, _ in cc.check({"answer": "55 inch.", "citations": []}, self.lib)], ["C7"])

    def test_not_stated_needs_no_citation(self):
        self.assertEqual(cc.check({"answer": "Not stated in the documents provided.", "citations": []}, self.lib), [])

    def test_label_formatting_is_tolerated(self):
        self.assertEqual(self.codes("At least 90 days.", "[NQT-ELV-SPC-001", "Rev C", "5.2 Recording retention",
                                    "retained for not less than 90 days"), [])


if __name__ == "__main__":
    unittest.main()
