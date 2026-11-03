"""Check every generated question against its case material with an independent LLM verifier (Bab 4).

The verifier (GLM-5.3) comes from a different model family than the generator (Qwen) and the internal judge
(DeepSeek), and it never sees the condition: the K1/K2/K3 questions of a case are shuffled under anonymous ids.
Per case it makes two calls: (1) answer each question from the material alone, without seeing the answer key;
(2) split each answer key and explanation into atomic claims, label them against the material, and say whether
the answer from (1) matches the key. Method adapted from the IEEE paper experiment (FActScore-style claims,
QA-based consistency).

Per question it records:
    claim_support   share of claims supported by the material (a 'supported' label needs a quote found in it)
    supported       1 if every claim is supported
    answerable      1 if the question can be answered from the material
    consistent      1 if answerable and that answer matches the key
    evidence_found  1 if the question's own evidence quote occurs in the material (no LLM)

Usage (from backend/):
    uv run python scripts/experiment/verify.py --case KS01   # one case first, check verifier.jsonl
    uv run python scripts/experiment/verify.py               # remaining cases (finished ones are skipped)
    uv run python scripts/experiment/verify.py --analyze     # hasil/verifikator_per_kondisi.csv (+ per Bloom)
"""

import argparse
import hashlib
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from typing import Any

from common import RESULTS_DIR, SET_DIR, latest_runs, load_cases, load_materials, write_csv
from langchain_openai import ChatOpenAI
from metrics import summarize

from app.services.llm import deepinfra_client_kwargs

VERIFIER_MODEL = "zai-org/GLM-5.3"
VERIFIER_JSONL = SET_DIR / "verifier.jsonl"
VALUES = ["claim_support", "supported", "answerable", "consistent", "evidence_found"]

SYS_VERIFIER = (
    "Anda adalah verifikator faktual yang teliti. Nilai HANYA berdasarkan teks SUMBER yang diberikan, "
    "bukan pengetahuan Anda sendiri. Respons HARUS JSON valid tanpa markdown code block."
)

ANSWER_PROMPT = """Jawab setiap soal berikut HANYA dengan informasi dari SUMBER. Jawab setiap soal secara terpisah.
Jika SUMBER tidak memuat jawabannya, set answerable = false.

SUMBER:
{source}

# DAFTAR SOAL
{questions}

OUTPUT JSON:
{{"answers": [{{"id": "P1", "answerable": true, "answer": "..."}}]}}
"""

JUDGE_PROMPT = """Nilai setiap paket soal berikut secara TERPISAH dan HANYA berdasarkan SUMBER.

SUMBER:
{source}

# PAKET SOAL
{packages}

Untuk SETIAP paket:
1. claims: uraikan EXPECTED ANSWER, EXPLANATION, dan fakta materi yang diandaikan QUESTION menjadi klaim faktual atomik
   (satu klaim = satu fakta sederhana; abaikan perintah dan opini). Skenario atau ilustrasi yang sengaja dibuat pada
   soal penerapan (nama tokoh, kejadian rekaan) bukan klaim materi dan tidak perlu diuraikan. Label tiap klaim:
   "supported" (dinyatakan/tersirat jelas di SUMBER), "not_supported" (tidak ada di SUMBER), "contradicted" (bertentangan).
   Untuk "supported"/"contradicted" isi evidence dengan kalimat yang DISALIN PERSIS dari SUMBER; klaim tanpa kutipan
   yang benar dianggap not_supported.
2. equivalent: apakah REFERENCE ANSWER (jawaban dari SUMBER) setara maknanya dengan EXPECTED ANSWER
   (inti fakta sama, boleh beda redaksi). Jika REFERENCE ANSWER kosong, isi false.

OUTPUT JSON:
{{"results": [{{"id": "P1", "claims": [{{"claim": "...", "label": "supported", "evidence": "..."}}], "equivalent": true}}]}}
"""


def _compact(text: str) -> str:
    # PDF extraction splits hyphenated words and drops the 'fi'/'fl' ligature, so compare letters only, without 'f'
    return re.sub(r"[^0-9a-z]", "", (text or "").lower()).replace("f", "")


def evidence_found(evidence: str, text: str, n: int = 12, threshold: float = 0.8) -> bool:
    """True if at least 80% of the quote's character 12-grams occur in `text` (tolerates PDF artifacts)."""
    ev, src = _compact(evidence), _compact(text)
    if len(ev) < n:
        return bool(ev) and ev in src
    grams = [ev[i : i + n] for i in range(len(ev) - n + 1)]
    return sum(g in src for g in grams) / len(grams) >= threshold


@cache
def _verifier() -> ChatOpenAI:
    # GLM-5.3 reasons before answering, so it needs far more room and time than the app's 2048-token stages
    return ChatOpenAI(model=VERIFIER_MODEL, temperature=0.0, max_tokens=16384,  # pyright: ignore[reportCallIssue]
                      model_kwargs={"response_format": {"type": "json_object"}},
                      **{**deepinfra_client_kwargs(), "timeout": 300})


def _ask(prompt: str) -> dict[str, Any]:
    reply = _verifier().invoke([("system", SYS_VERIFIER), ("human", prompt)])
    return json.loads(str(reply.content))


def verify_case(case_id: str, source: str, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Two verifier calls for all questions of one case, anonymised and shuffled."""
    order = sorted(items, key=lambda i: hashlib.md5(f"{case_id}|{i['kondisi']}|{i['no']}".encode()).hexdigest())
    pid = {f"P{k}": item for k, item in enumerate(order, 1)}
    questions = "\n".join(f"[{k}] QUESTION: {i['question']}" for k, i in pid.items())
    answers = {str(a.get("id")): a for a in _ask(ANSWER_PROMPT.format(source=source, questions=questions)).get("answers", [])}

    def ref_answer(k: str) -> str:
        a = answers.get(k, {})
        return str(a.get("answer") or "").strip() if a.get("answerable") else ""

    packages = "\n\n".join(
        f"[{k}]\nQUESTION: {i['question']}\nEXPECTED ANSWER: {i.get('answer')}\nEXPLANATION: {i.get('explanation')}\n"
        f"REFERENCE ANSWER: {ref_answer(k)}"
        for k, i in pid.items()
    )
    judged = {str(r.get("id")): r for r in _ask(JUDGE_PROMPT.format(source=source, packages=packages)).get("results", [])}

    rows = []
    for k, item in pid.items():
        if k not in judged:
            raise RuntimeError(f"{case_id}: verifikator tidak menilai {k}")
        claims = [c for c in judged[k].get("claims") or [] if isinstance(c, dict)]
        # A 'supported' label only counts when its quote really is in the material
        ok = [str(c.get("label")).lower() == "supported" and evidence_found(str(c.get("evidence", "")), source)
              for c in claims]
        answerable = int(bool(ref_answer(k)))
        rows.append({
            "case_id": case_id, "kondisi": item["kondisi"], "no": item["no"], "bloom": item["bloom"],
            "claim_support": round(sum(ok) / len(ok), 4) if ok else 0.0,
            "supported": int(bool(ok) and all(ok)),
            "answerable": answerable,
            "consistent": int(answerable and bool(judged[k].get("equivalent"))),
            "evidence_found": int(evidence_found(item.get("grounding_evidence") or "", source)),
            "model": VERIFIER_MODEL, "claims": claims, "reference_answer": ref_answer(k),
        })
    return rows


def run(case_filter: list[str] | None) -> None:
    cases = {c["case_id"]: c for c in load_cases()}
    materials = load_materials()
    done = {json.loads(line)["case_id"] for line in VERIFIER_JSONL.open(encoding="utf-8")} if VERIFIER_JSONL.exists() else set()
    by_case: dict[str, list[dict[str, Any]]] = {}
    for (case_id, condition), r in sorted(latest_runs().items()):
        for no, q in enumerate(r.get("questions", []), 1):
            by_case.setdefault(case_id, []).append(
                {**q, "kondisi": condition, "no": no, "bloom": cases[case_id]["bloom_level"]})
    todo = [(c, items) for c, items in sorted(by_case.items())
            if c not in done and (not case_filter or c in case_filter)]
    write_lock = threading.Lock()

    def one(case_id: str, items: list[dict[str, Any]]) -> None:
        try:
            rows = verify_case(case_id, materials[case_id][0]["teks"], items)
        except Exception as e:  # a failed case is retried on the next run
            print(case_id, "gagal:", type(e).__name__, str(e)[:120], flush=True)
            return
        with write_lock, VERIFIER_JSONL.open("a", encoding="utf-8") as f:
            f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        print(case_id, " ".join(f"{r['kondisi']}:{r['supported']}{r['consistent']}" for r in rows), flush=True)

    # The reasoning verifier takes minutes per case, so check several cases at once
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(lambda t: one(*t), todo))


def analyze() -> None:
    rows = [json.loads(line) for line in VERIFIER_JSONL.open(encoding="utf-8")]
    write_csv(RESULTS_DIR / "verifikator_per_kondisi.csv", summarize(rows, ["kondisi"], VALUES))
    write_csv(RESULTS_DIR / "verifikator_per_kondisi_bloom.csv", summarize(rows, ["kondisi", "bloom"], VALUES))


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify generated questions against the case material.")
    parser.add_argument("--case", action="append", help="Only these case_id values (repeatable)")
    parser.add_argument("--analyze", action="store_true", help="Summarise verifier.jsonl instead of verifying")
    args = parser.parse_args()
    analyze() if args.analyze else run(args.case)


if __name__ == "__main__":
    assert evidence_found("menggunakan uang dengan cermat", "Menghemat berarti menggunakan uang dengan cermat.")
    assert not evidence_found("tumbuhan menghasilkan oksigen", "Menghemat berarti menggunakan uang dengan cermat.")
    main()
