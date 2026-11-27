"""Check a cited answer against the documents and the register. Knows nothing about the right answer.

Each answer is {"answer": str, "citations": [{"doc", "rev", "clause", "quote"}]}.
  C1  the cited document and revision exist
  C2  the cited revision is the current one in the register
  C3  the cited clause exists in that revision
  C4  the quote appears, word for word, in that clause (or in an approved amendment to it)
  C5  every number in the answer appears in a cited clause
  C6  the cited clause has an approved amendment that the answer does not cite
  C7  the answer states something but cites nothing
"""
import json
import re

import kb

NOT_STATED = re.compile(r"not stated|not specified|no information|do not (state|specify|answer)|does not (state|specify)", re.I)


def norm(s):
    s = s.replace("–", "-").replace("—", "-").replace("’", "'").replace("“", '"').replace("”", '"')
    return " ".join(s.split()).strip(" .\"'").lower()


class Library:
    """Every clause of every file, keyed by (doc, rev, clause), plus the register."""
    def __init__(self, register=None):
        self.register = register or kb.Register()
        self.clauses = {}
        for p in kb.corpus_files():
            for c in kb.chunk_clauses(p):
                c.status = self.register.status(c)
                key = (c.doc, c.rev, c.clause)
                # the controlled file wins over an uncontrolled copy with the same header
                if key not in self.clauses or c.status != "Uncontrolled":
                    self.clauses[key] = c
        self.amended = {}
        for (d, rv, cl), tq in self.register.amendments().items():
            self.amended[(d, rv, cl)] = tq

    def text(self, doc, rev, clause):
        c = self.clauses.get((doc, rev, clause))
        return c.text if c else None

    def tq_response(self, tq):
        rev = self.register.current_rev(tq)
        return self.text(tq, rev, "R") or ""


def parse(raw):
    """Model output to dict. Tolerates a code fence around the JSON."""
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def clean_id(s):
    """Tolerate label formatting in the model's citation: '[NQT-..', 'Rev C', 'clause 5.2 Recording retention'."""
    s = str(s or "").strip().strip("[]").strip()
    s = re.sub(r"^(rev(ision)?\.?\s*)", "", s, flags=re.I)
    s = re.sub(r"^(clause\s*)", "", s, flags=re.I)
    return s.split()[0].rstrip(",]") if s else ""


def check(ans, lib):
    """Return a list of (code, message). An empty list means the answer passes every check."""
    flags = []
    if ans is None:
        return [("C0", "not valid JSON")]
    text = str(ans.get("answer", ""))
    cites = ans.get("citations") or []
    if not cites:
        if not NOT_STATED.search(text):
            flags.append(("C7", "answer gives no citation"))
        return flags
    cited_text, cited_keys = "", set()
    for ct in cites:
        doc, rev, clause = clean_id(ct.get("doc")), clean_id(ct.get("rev")), clean_id(ct.get("clause"))
        quote = str(ct.get("quote", ""))
        cited_keys.add(doc)
        revs = {k[1] for k in lib.clauses if k[0] == doc}
        if not revs or rev not in revs:
            flags.append(("C1", f"{doc} Rev {rev} is not in the document set"))
            continue
        status = lib.register.by_key.get((doc, rev), {}).get("status", "Uncontrolled")
        if status not in ("Current", "Approved", "Rejected"):
            cur = lib.register.current_rev(doc)
            flags.append(("C2", f"{doc} Rev {rev} is {status.lower()} (current: Rev {cur})"))
        body = lib.text(doc, rev, clause)
        if body is None:
            flags.append(("C3", f"clause {clause} does not exist in {doc} Rev {rev}"))
            continue
        allowed = [body]
        tq = lib.amended.get((doc, rev, clause))
        if tq:
            allowed.append(lib.tq_response(tq))
        if not quote.strip() or not any(norm(quote) in norm(a) for a in allowed):
            flags.append(("C4", f"quote is not in {doc} Rev {rev} clause {clause}"))
        cited_text += " " + " ".join(allowed)
        if tq and tq not in {clean_id(c.get("doc")) for c in cites}:
            flags.append(("C6", f"{doc} clause {clause} is amended by {tq}, which the answer does not cite"))
    ids = " ".join(f"{clean_id(c.get('doc'))} {clean_id(c.get('clause'))}" for c in cites)
    for n in re.findall(r"(?<![\w.])\d+(?:[.,]\d+)?", text):
        if n in ids or n.replace(",", ".") in cited_text:
            continue
        if re.search(r"(?<![\w.])" + re.escape(n) + r"(?![\d])", cited_text) is None:
            flags.append(("C5", f"the number {n} in the answer is not in any cited clause"))
    return flags
