"""A small project knowledge base: clause chunking, lexical retrieval, and revision awareness.

Standard library only. Pieces, each switchable so they can be measured one at a time:
  chunk_windows / chunk_clauses   fixed-size windows, or one chunk per numbered clause
  BM25                            word-level lexical ranking
  CharNgrams                      character 4-gram TF-IDF (tolerant of 'Cat6A' vs 'Category 6A', plurals)
  rrf                             reciprocal rank fusion of several rankings
  expand                          query expansion from a project glossary
  Register                        the document register: drops superseded revisions and
                                  uncontrolled copies, attaches approved TQ amendments to their clause
"""
import csv
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).parent
CORPUS = HERE / "corpus"

HEADING = re.compile(r"^(\d+(?:\.\d+)*|[QR])\s+(\S.*)$")
STOP = set("a an and are as at be by can do does for from has have how in is it must of on or shall should "
           "the this to we what when which with each all any not no our there their be been need needs "
           "required require requires use used using".split())


@dataclass
class Chunk:
    cid: str            # unique id
    file: str           # path relative to corpus/
    doc: str            # document number, read from the file header
    rev: str            # revision, read from the file header
    clause: str         # clause number ('' for window chunks)
    heading: str
    text: str
    title: str = ""     # document title, read from the file header
    start: int = 0      # character span in the file (for window scoring)
    end: int = 0
    status: str = "?"   # Current / Superseded / Approved / Rejected / Uncontrolled
    amended_by: list = field(default_factory=list)

    def label(self):
        where = f"clause {self.clause} {self.heading}" if self.clause else f"chars {self.start}-{self.end}"
        return f"[{self.doc} Rev {self.rev}, {where}]"


def read_header(text):
    lines = text.split("\n")
    doc, title = lines[1].split(None, 1)
    rev = re.search(r"Revision (\S+)", lines[2]).group(1)
    return doc, rev, title.strip()


def corpus_files():
    return sorted(p for p in CORPUS.rglob("*.txt"))


def chunk_clauses(path):
    text = path.read_text(encoding="utf-8")
    doc, rev, title = read_header(text)
    out, cur = [], None
    pos = 0
    for line in text.split("\n"):
        m = HEADING.match(line)
        if m and (m.group(1) in "QR" or m.group(1)[0].isdigit()) and len(line) < 80:
            cur = Chunk(f"{path.relative_to(CORPUS)}#{m.group(1)}", str(path.relative_to(CORPUS)), doc, rev,
                        m.group(1), m.group(2), "", title=title, start=pos)
            out.append(cur)
        elif cur is not None and line.strip():
            cur.text = (cur.text + " " + line.strip()).strip()
            cur.end = pos + len(line)
        pos += len(line) + 1
    return out


def chunk_windows(path, size=400, overlap=100):
    text = path.read_text(encoding="utf-8")
    doc, rev, _ = read_header(text)
    out, i = [], 0
    while i < len(text):
        out.append(Chunk(f"{path.relative_to(CORPUS)}@{i}", str(path.relative_to(CORPUS)), doc, rev, "", "",
                         text[i:i + size], start=i, end=min(len(text), i + size)))
        i += size - overlap
    return out


def tokens(s):
    """Lower-case word tokens that keep engineering tokens whole (802.3bt, 6a, ip66, 4.1, u/ftp),
    plus their parts, so 'U/FTP' also matches 'FTP'."""
    out = []
    for t in re.findall(r"[a-z0-9]+(?:[./\-][a-z0-9]+)*", s.lower()):
        if t in STOP:
            continue
        out.append(t)
        parts = re.split(r"[./\-]", t)
        if len(parts) > 1:
            out += [p for p in parts if p and p not in STOP]
    return out


class BM25:
    def __init__(self, docs, k1=1.2, b=0.75):
        self.toks = [tokens(d) for d in docs]
        self.k1, self.b = k1, b
        self.avg = sum(map(len, self.toks)) / max(1, len(self.toks))
        df = Counter(t for ts in self.toks for t in set(ts))
        n = len(self.toks)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.tf = [Counter(ts) for ts in self.toks]

    def scores(self, query):
        q = tokens(query)
        out = []
        for tf, ts in zip(self.tf, self.toks):
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(ts) / self.avg))
            out.append(s)
        return out


class CharNgrams:
    """TF-IDF cosine on character 4-grams within words."""
    def __init__(self, docs, n=4):
        self.n = n
        grams = [self._grams(d) for d in docs]
        df = Counter(g for gs in grams for g in set(gs))
        N = len(docs)
        self.idf = {g: math.log(N / f) + 1 for g, f in df.items()}
        self.vecs = [self._vec(gs) for gs in grams]

    def _grams(self, s):
        out = []
        for w in re.findall(r"[a-z0-9]+", s.lower()):
            if w in STOP:
                continue
            w = f" {w} "
            out += [w[i:i + self.n] for i in range(max(1, len(w) - self.n + 1))]
        return out

    def _vec(self, grams):
        tf = Counter(grams)
        v = {g: c * self.idf.get(g, 0.0) for g, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {g: x / norm for g, x in v.items()}

    def scores(self, query):
        q = self._vec(self._grams(query))
        return [sum(w * v.get(g, 0.0) for g, w in q.items()) for v in self.vecs]


def ranking(scores):
    return sorted(range(len(scores)), key=lambda i: -scores[i])


def rrf(rankings, k=60):
    fused = defaultdict(float)
    for r in rankings:
        for pos, i in enumerate(r):
            fused[i] += 1.0 / (k + pos + 1)
    return sorted(fused, key=lambda i: -fused[i])


def load_glossary(path=CORPUS / "glossary.csv"):
    with open(path, encoding="utf-8") as f:
        return [(r["term"].lower(), r["expansion"]) for r in csv.DictReader(f)]


def expand(query, glossary):
    q = query.lower()
    extra = [exp for term, exp in glossary if re.search(r"\b" + re.escape(term) + r"\b", q)]
    return query + (" " + " ".join(extra) if extra else "")


class Register:
    """The document register is the authority on which revision is current. A file whose
    document number and revision are not in the register, at that path, is an uncontrolled copy."""
    def __init__(self, path=CORPUS / "register.csv"):
        with open(path, encoding="utf-8") as f:
            self.rows = list(csv.DictReader(f))
        self.by_key = {(r["doc_no"], r["rev"]): r for r in self.rows}

    def status(self, chunk):
        r = self.by_key.get((chunk.doc, chunk.rev))
        if r is None or r["file"] != chunk.file:
            return "Uncontrolled"
        return r["status"]

    def current_rev(self, doc):
        for r in self.rows:
            if r["doc_no"] == doc and r["status"] in ("Current", "Approved", "Rejected"):
                return r["rev"]
        return None

    def amendments(self):
        """Approved TQs that amend a clause: {(doc, rev, clause): tq_doc_no}."""
        out = {}
        for r in self.rows:
            if r["type"] == "TQ" and r["status"] == "Approved" and r["amends"]:
                d, rv, c = r["amends"].split("|")
                out[(d, rv, c)] = r["doc_no"]
        return out


def build(chunking="clauses", register=None):
    """Return the chunk list. With a register: statuses set, superseded and uncontrolled chunks
    dropped, and each amended clause carries the text of the approved TQ response."""
    chunks = []
    for p in corpus_files():
        chunks += chunk_clauses(p) if chunking == "clauses" else chunk_windows(p)
    if register is None:
        return chunks
    for c in chunks:
        c.status = register.status(c)
    kept = [c for c in chunks if c.status in ("Current", "Approved", "Rejected")]
    responses = {c.doc: c for c in kept if c.clause == "R"}
    for key, tq in register.amendments().items():
        for c in kept:
            if (c.doc, c.rev, c.clause) == key and tq in responses:
                c.amended_by.append(tq)
                c.text += f" [AMENDED by {tq} (approved): {responses[tq].text}]"
    return kept


class Retriever:
    def __init__(self, chunks, method="bm25", glossary=None, lookup=False):
        self.chunks, self.method, self.glossary, self.lookup = chunks, method, glossary, lookup
        # A clause chunk is indexed with its address: document title and clause number, so that
        # "clause 5.3 of the cabling spec" can be found. A window has no address to index.
        docs = [f"{c.title} clause {c.clause} {c.heading} {c.text}" if c.clause else c.text for c in chunks]
        self.bm25 = BM25(docs)
        self.char = CharNgrams(docs) if method == "hybrid" else None

    def search(self, query, k=5):
        q = expand(query, self.glossary) if self.glossary else query
        r1 = ranking(self.bm25.scores(q))
        order = rrf([r1, ranking(self.char.scores(q))]) if self.char else r1
        ref = CLAUSE_REF.search(query) if self.lookup else None
        if ref:
            # The user named a clause: that is an address to look up, not a phrase to search for.
            order = sorted(order, key=lambda i: self.chunks[i].clause != ref.group(1))
        return [self.chunks[i] for i in order[:k]]


CLAUSE_REF = re.compile(r"\b(?:clause|section|para(?:graph)?)\s+(\d+(?:\.\d+)*)", re.I)
