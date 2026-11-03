"""Build the experiment cases: one case per textbook of the account, so every class and subject is covered.

The case material is a single chunk per book, curated in two steps:

1. `--candidates`: every chapter's most informative content chunks are trimmed to whole sentences, extraction
   debris is filtered out, and the evaluator model rates the rest. The best ones per book are written to
   material_candidates.txt/.json for the researcher to read.
2. `--picks material_picks.json`: the researcher's choice per book ({filename: {chunk_id, dari, sampai, topik}}),
   where `dari`/`sampai` cut the chunk to a clean run of sentences. This writes cases.csv and materials.json.
   run_conditions.py gives that exact text to the system as its only context, so teachers and system share it.

Bloom levels rotate C1-C4 within each subject.

Usage (from backend/):
    uv run python scripts/experiment/build_cases.py --email <account email> --candidates
    uv run python scripts/experiment/build_cases.py --email <account email> --picks data/experiment/material_picks.json
"""

import argparse
import csv
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from common import CASE_COLUMNS, CASES_CSV, EXP_DIR, MATERIALS_JSON
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.database import get_session
from app.core.migrations import init_db
from app.models.db_models import Document, User
from app.services.generation.planner import source_reference
from app.services.generation.stage_runners import extract_json_object
from app.services.llm import get_chat_model
from app.services.retrieval.capacity import MIN_CHUNK_CHARS, PREFERRED_CATEGORIES, informative_sentence_count
from app.services.retrieval.hybrid_search import is_exercise_or_instruction_chunk
from app.services.retrieval.retriever import extract_chapter_number, load_document_chunks

BLOOM = ["C1", "C2", "C3", "C4"]
MIN_QUALITY = 4
MIN_TIDY_CHARS = 350
CANDIDATES_JSON = EXP_DIR / "material_candidates.json"
CANDIDATES_TXT = EXP_DIR / "material_candidates.txt"
QUALITY_PROMPT = """Teks berikut adalah potongan buku pelajaran SD hasil ekstraksi PDF yang akan diberikan kepada guru
sebagai bahan menyusun soal. Periksa dengan ketat, kalimat demi kalimat.
Skor 5 hanya jika SEMUA kalimat utuh dan nyambung satu sama lain, berisi penjelasan materi (daftar fakta,
aturan, atau langkah yang jelas juga boleh), dan cukup untuk menyusun satu soal.
Turunkan skor menjadi 3 atau kurang jika ada SALAH SATU dari:
- kalimat yang tercampur atau tidak nyambung (misalnya akibat tata letak dua kolom atau keterangan gambar yang menyela);
- kata atau kalimat yang berulang;
- identitas buku (penulis, penerbit, tahun), tujuan pembelajaran, kata kunci, atau judul yang menempel ke kalimat;
- isian kosong, soal latihan, pilihan jawaban, atau perintah kegiatan yang mendominasi;
- percakapan tokoh yang bukan penjelasan materi.
Tuliskan juga topik materinya dalam 2 sampai 6 kata, tanpa kata "bab" dan tanpa tanda baca di akhir.
Jawab dalam JSON: {{"skor": 1-5, "alasan": "...", "topik": "..."}}

Teks:
{text}"""



def _judge_json(system: str, prompt: str) -> dict[str, Any]:
    """The evaluator model (not the generator) rates the material, at temperature 0."""
    resp = get_chat_model(is_judge=True, temperature=0.0).invoke([SystemMessage(content=system), HumanMessage(content=prompt)])
    return extract_json_object(resp.content if isinstance(resp.content, str) else str(resp.content))


def tidy(text: str) -> str:
    """Whole sentences only: drop a cut-off start and end, collapse whitespace, undo byte-swapped letters."""
    t = "".join(chr(ord(ch) >> 8) if ord(ch) & 0xFF == 0 and 0x20 < ord(ch) >> 8 < 0x7F else ch for ch in text)
    t = " ".join(t.split())
    if t and not (t[0].isupper() or t[0].isdigit()):
        m = re.search(r"[.!?]\s+(?=[A-Z0-9])", t)
        t = t[m.end():] if m else t
    while True:
        ends = list(re.finditer(r"[.!?](?=\s|$)", t))
        t = t[:ends[-1].end()] if ends else t
        # A dangling list marker ("... 5." / "... c.") ends no sentence: cut back to the one before it
        m = re.search(r"\s(?:\d{1,2}|[a-zA-Z])[.)]$", t)
        if not m:
            return t
        t = t[:m.start()]


# Extraction debris a teacher should never get as material
_BROKEN = [
    re.compile(p, re.IGNORECASE) for p in (
        r"penulis\s*:", r"\bISBN\b", r"tujuan pembelajaran", r"kata kunci",
        r"(?:\b\d{1,2}\.\s*){3,}(?=\s|$)",  # empty numbered answer lines "1. 2. 3."
        r"\b(\w{3,})\.\s+\1\.",  # a word repeated across a sentence break: "bergerak. bergerak."
        r"\?\s*\?",
    )
]


def looks_broken(text: str) -> bool:
    return any(p.search(text) for p in _BROKEN)


def rate(text: str) -> dict[str, Any]:
    out = _judge_json("Kamu guru SD yang teliti memeriksa kelayakan bahan ajar.", QUALITY_PROMPT.format(text=text))
    try:
        score = int(out.get("skor") or 0)
    except (TypeError, ValueError):
        score = 0
    return {"skor": score, "alasan": str(out.get("alasan") or ""), "topik": str(out.get("topik") or "").strip()}


def candidates(content: list[dict[str, Any]], per_chapter: int, keep: int) -> list[dict[str, Any]]:
    """The book's best-rated tidied chunks (evaluator score >= MIN_QUALITY), best first."""
    pool = []
    for chapter in _chapters(content):
        ranked = sorted((c for c in content if c["metadata"]["chapter"] == chapter),
                        key=lambda c: informative_sentence_count(c["text"]), reverse=True)
        pool += [(c, tidy(c["text"])) for c in ranked[:per_chapter]]
    pool = [(c, t) for c, t in pool if len(t) >= MIN_TIDY_CHARS and not looks_broken(t)]
    with ThreadPoolExecutor(max_workers=6) as ex:
        ratings = list(ex.map(lambda ct: rate(ct[1]), pool))
    rows = [
        {"chunk_id": c["id"], "bab": c["metadata"]["chapter"], "sumber": source_reference(c), "skor": r["skor"],
         "alasan": r["alasan"], "topik": r["topik"], "teks": t, "_rank": informative_sentence_count(t)}
        for (c, t), r in zip(pool, ratings, strict=True) if r["skor"] >= MIN_QUALITY
    ]
    rows.sort(key=lambda r: (r["skor"], r["_rank"]), reverse=True)
    return [{k: v for k, v in r.items() if k != "_rank"} for r in rows[:keep]]


def cut(text: str, start: str | None, end: str | None) -> str:
    """The part of `text` from the first `start` to the end of the first `end` after it."""
    i = text.index(start) if start else 0
    j = text.index(end, i) + len(end) if end else len(text)
    return text[i:j].strip()


def _content_chunks(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        c for c in chunks
        if c["metadata"].get("category") in PREFERRED_CATEGORIES
        and len(c["text"]) >= MIN_CHUNK_CHARS and not is_exercise_or_instruction_chunk(c["text"])
        and extract_chapter_number(c["metadata"].get("chapter"))
    ]


def _chapters(chunks: list[dict[str, Any]]) -> list[str]:
    """Chapters in book order."""
    first: dict[str, int] = {}
    for c in chunks:
        first.setdefault(c["metadata"]["chapter"], c["metadata"].get("chunk_index", 0))
    return sorted(first, key=first.__getitem__)


def _kelas(filename: str) -> str:
    m = re.search(r"Kelas_(\d+)", filename)
    return m.group(1) if m else ""


def _pages(chunks: list[dict[str, Any]]) -> str:
    pages = sorted({c["metadata"].get("page_number") for c in chunks if c["metadata"].get("page_number")})
    if not pages:
        return ""
    return str(pages[0]) if pages[0] == pages[-1] else f"{pages[0]}-{pages[-1]}"


def _account_docs(email: str) -> list[tuple[str, str, str]]:
    with get_session() as db:
        user = db.query(User).filter(User.email == email.lower()).first()
        if user is None:
            raise SystemExit(f"Akun {email} tidak ada. Jalankan setup_account.py dulu.")
        docs = [(d.id, d.subject, d.filename) for d in
                db.query(Document).filter(Document.user_id == user.id, Document.status == "ready").all()]
    return sorted(docs, key=lambda d: (d[1], int(_kelas(d[2]) or 0)))


def write_candidates(docs: list[tuple[str, str, str]]) -> None:
    out: dict[str, list[dict[str, Any]]] = {}
    for doc_id, _, filename in docs:
        out[filename] = candidates(_content_chunks(load_document_chunks(doc_id)), per_chapter=8, keep=6)
        print(f"{filename}: {len(out[filename])} kandidat")
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    CANDIDATES_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    with CANDIDATES_TXT.open("w", encoding="utf-8") as f:
        for filename, rows in out.items():
            for r in rows:
                f.write(f"===== {filename} | {r['chunk_id']} | {r['sumber']} | skor {r['skor']} | {r['topik']}\n{r['teks']}\n\n")
    print(f"-> {CANDIDATES_TXT}")


def write_cases(docs: list[tuple[str, str, str]], picks: dict[str, dict[str, str]], num_questions: int) -> None:
    from app.models.db_models import Chunk
    from app.services.retrieval.retriever import chunk_dict

    cases, materials = [], {}
    per_subject: dict[str, int] = {}
    for doc_id, subject, filename in docs:
        pick = picks.get(filename)
        if not pick:
            print(f"Lewati {filename}: belum dipilih.")
            continue
        with get_session() as db:
            row = db.get(Chunk, pick["chunk_id"])
            if row is None or row.document_id != doc_id:
                raise SystemExit(f"{filename}: chunk {pick['chunk_id']} tidak ada di buku ini")
            chunk = chunk_dict(row)
        text = cut(tidy(chunk["text"]), pick.get("dari"), pick.get("sampai"))
        # Figure captions or headings glued into a sentence, listed by the researcher
        for debris in pick.get("buang", []):
            if debris not in text:
                raise SystemExit(f"{filename}: teks yang dibuang tidak ditemukan: {debris!r}")
            text = " ".join(text.replace(debris, " ").split())
        idx = per_subject.get(subject, 0)
        per_subject[subject] = idx + 1
        case_id = f"KS{len(cases) + 1:02d}"
        cases.append({
            "case_id": case_id, "document_id": doc_id, "kelas": _kelas(filename), "mapel": subject,
            "bab": chunk["metadata"]["chapter"], "topik": pick["topik"], "halaman": _pages([chunk]),
            "bloom_level": BLOOM[idx % len(BLOOM)], "num_questions": num_questions,
        })
        # Chapter and page only: extracted section headings are often debris ("• Joging • Seimbang")
        source = f"{chunk['metadata']['chapter']} (Hal. {chunk['metadata'].get('page_number')})"
        materials[case_id] = [{"chunk_id": chunk["id"], "sumber": source,
                               "halaman": chunk["metadata"].get("page_number"), "teks": text}]
        print(f"{case_id} {subject} kelas {_kelas(filename)} | {pick['topik']} | {cases[-1]['bloom_level']} | {len(text)} huruf")

    with CASES_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CASE_COLUMNS)
        writer.writeheader()
        writer.writerows(cases)
    MATERIALS_JSON.write_text(json.dumps(materials, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(cases)} kasus -> {CASES_CSV}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build experiment cases covering every book of an account.")
    parser.add_argument("--email", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--candidates", action="store_true", help="Write rated material candidates per book")
    mode.add_argument("--picks", type=Path, help="JSON with the chosen chunk per book")
    parser.add_argument("--num-questions", type=int, default=1)
    args = parser.parse_args()
    init_db()

    docs = _account_docs(args.email)
    if args.candidates:
        write_candidates(docs)
    else:
        write_cases(docs, json.loads(args.picks.read_text(encoding="utf-8")), args.num_questions)


if __name__ == "__main__":
    main()
