"""Generate questions for every experiment case under the three conditions of the component test.

K1  structured prompt without RAG and without self-refinement: Stage 2-4 get only the case parameters
    (class, subject, chapter, topic), no book text, so Stage 1 has nothing to analyse and is skipped.
K2  structured prompt with RAG, without self-refinement: the app pipeline with one attempt per question and
    no replacement (top-up) round; validation still runs, so its status is recorded. The retrieved context is
    the case's single material chunk (materials.json), the same text the teachers get.
K3  structured prompt with RAG and the Self-Refinement Loop: the app pipeline as deployed (one repair attempt
    plus the replacement round).

Material, parameters, models, and generation settings are the same in all three conditions. Results are
appended to data/experiment/generated.jsonl; a (case, condition) that already succeeded is skipped, so the
script can be re-run after an interruption.

Usage (from backend/, with the backend server stopped):
    uv run python scripts/experiment/run_conditions.py
    uv run python scripts/experiment/run_conditions.py --condition K2 --case KS01
"""

import argparse
import asyncio
import json
import logging
import subprocess
import time
from datetime import UTC, datetime
from typing import Any

from common import (
    CONDITION_LABELS,
    CONDITIONS,
    EXP_SET,
    GENERATED_JSONL,
    RUN_CONFIG_JSON,
    SET_DIR,
    latest_runs,
    load_cases,
    load_materials,
)

from app.core.config import get_settings
from app.core.database import get_session
from app.core.migrations import init_db
from app.models.db_models import ChatSession, Chunk, Document
from app.services.chat.state_manager import ChatStateManager
from app.services.generation.graph.session_nodes import generate_questions, retrieve_context, top_up_questions
from app.services.generation.graph.state import count_final
from app.services.generation.messages import format_generation_summary
from app.services.generation.planner import NO_FEW_SHOT, bloom_order, normalize_bloom_level
from app.services.generation.schemas import ContentAnalysis
from app.services.generation.stage_runners import (
    run_stage2_cognitive_planning,
    run_stage3_question_blueprint,
    run_stage4_question_generation,
)
from app.services.llm import get_chat_model
from app.services.questions.repository import save_questions
from app.services.retrieval.retriever import chunk_dict

logger = logging.getLogger("experiment")

_KEEP = ["question", "question_type", "answer", "explanation", "bloom_level", "knowledge_point",
         "grounding_evidence", "source_reference", "chunk_id", "status", "refinement_count"]


def _record(q: dict[str, Any]) -> dict[str, Any]:
    out = {k: q.get(k) for k in _KEEP}
    out["validation_logs"] = [
        {k: log.get(k) for k in ("attempt_number", "layer", "verdict", "score_or_verdict", "feedback")}
        for log in q.get("validation_logs", [])
    ]
    return out


async def run_without_rag(case: dict[str, Any]) -> list[dict[str, Any]]:
    level = normalize_bloom_level(case["bloom_level"]) or "C2-Memahami"
    topic = case["topik"]
    analysis = ContentAnalysis(topic=topic, key_concepts=[topic])
    plan, _ = await run_stage2_cognitive_planning(get_chat_model(is_judge=False, temperature=0.2), analysis, level, 1)
    context = (
        "Tidak ada teks buku yang diberikan. Susun soal untuk peserta didik "
        f"kelas {case.get('kelas') or '-'} SD mata pelajaran {case.get('mapel') or '-'}, "
        f"{case.get('bab') or 'bab terkait'}, topik '{topic}', berdasarkan pengetahuan yang sesuai Kurikulum Merdeka."
    )
    model = get_chat_model(is_judge=False, temperature=0.4)
    questions: list[dict[str, Any]] = []
    for _ in range(case["num_questions"]):
        focus = topic
        if questions:
            focus += ". Jangan mengulang soal berikut: " + " | ".join(q["question"] for q in questions)
        blueprint, _ = await run_stage3_question_blueprint(model, analysis, plan, focus, 1)
        q_type = blueprint.question_type or plan.recommended_question_format or "esai"
        pkg, _ = await run_stage4_question_generation(model, context, blueprint, level, q_type, NO_FEW_SHOT, 1)
        questions.append({
            "question": pkg.question, "question_type": pkg.question_type or q_type, "answer": pkg.expected_answer,
            "explanation": pkg.explanation, "bloom_level": level, "knowledge_point": pkg.knowledge_point,
            "grounding_evidence": pkg.grounding_evidence, "status": "tidak_divalidasi", "refinement_count": 0,
        })
    return questions


def first_attempt(q: dict[str, Any]) -> dict[str, Any]:
    """K2 view of a K3 question: the package as first generated, with the status one attempt would give."""
    if not q.get("refinement_count"):
        return q
    return {**q, **q.get("initial_version", {}), "status": "needs_review", "refinement_count": 0,
            "validation_logs": [log for log in q.get("validation_logs", []) if log.get("attempt_number") == 1]}


async def run_with_rag(case: dict[str, Any], condition: str, paired: bool = False) -> list[dict[str, Any]]:
    settings = get_settings()
    # validation_input reads this per question, so switching it between runs is enough
    settings.validation.max_refinement_attempts = 2 if condition == "K3" else 1
    n = case["num_questions"]
    state: dict[str, Any] = {
        "session_id": f"exp-{case['case_id']}-{condition}",
        "document_id": case["document_id"],
        "user_prompt": case["topik"],
        "chapter": case.get("bab") or None,
        "bloom_level": case["bloom_level"],
        "num_questions": n,
        "retrieved_chunks": [], "reserve_chunks": [], "source_chunk_ids": [], "spare_items": [],
        "stage_cache": {}, "top_up_done": False, "validated_questions": [], "finalized_questions": [], "error": None,
    }
    material = load_materials().get(case["case_id"])
    if material:
        # Every condition and the teachers work from the same single case chunk
        with get_session() as db:
            chunk = db.get(Chunk, material[0]["chunk_id"])
            if chunk is None:
                raise RuntimeError(f"potongan materi {material[0]['chunk_id']} tidak ditemukan")
            # The tidied text (whole sentences) the teachers read, not the raw chunk with cut-off edges
            context = {**chunk_dict(chunk), "text": material[0]["teks"]}
            state.update({"retrieved_chunks": [context], "source_chunk_ids": [chunk.id]})
    else:
        state.update(retrieve_context(state))
    if state.get("error"):
        raise RuntimeError(state["error"])

    out = await generate_questions(state)
    state.update(out)
    validated = list(out.get("validated_questions", []))
    if not validated:
        raise RuntimeError(out.get("error") or "tidak ada kandidat soal")
    if condition == "K3" and not paired and count_final(validated) < n:
        state["validated_questions"] = validated
        validated += (await top_up_questions(state)).get("validated_questions", [])

    # Same selection as persist_questions, without writing to the app database
    finals = [q for q in validated if q.get("status") == "final"]
    reviews = [q for q in validated if q.get("status") != "final"]
    return sorted((finals + reviews)[:n], key=bloom_order)


def save_to_account(case: dict[str, Any], questions: list[dict[str, Any]]) -> None:
    """Store the K3 (full system) questions as a chat session of the document's owner, so they show in the app."""
    with get_session() as db:
        doc = db.get(Document, case["document_id"])
        if doc is None or doc.user_id is None:
            return
        session = ChatSession(document_id=doc.id, user_id=doc.user_id, generation_status="done",
                              generation_count=len(questions))
        db.add(session)
        db.flush()
        ChatStateManager(session.id, db).add_message(
            "user", f"[Eksperimen {case['case_id']}] Buatkan {case['num_questions']} soal {case['bloom_level']} "
                    f"tentang {case['topik']} ({case.get('bab') or '-'}).")
        db.commit()
        session_id = session.id
    saved = save_questions(session_id, questions, [q["chunk_id"] for q in questions if q.get("chunk_id")])
    with get_session() as db:
        ChatStateManager(session_id, db).add_message("assistant", format_generation_summary(saved))
        db.commit()


def _git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _write_run_config() -> None:
    s = get_settings()
    config = {
        "written_at": datetime.now(UTC).isoformat(),
        "git_commit": _git_commit(),
        "conditions": CONDITION_LABELS,
        "llm": {"generator": s.llm.generator_model, "judge": s.llm.judge_model, "embedding": s.llm.embedding_model,
                "max_tokens": s.llm.max_tokens},
        "retrieval": s.retrieval.model_dump(),
        "chunking": s.chunking.model_dump(),
        "fast_reject_threshold": s.validation.fast_reject_threshold,
        "max_refinement_attempts": {"K2": 1, "K3": 2},
        "experiment_set": EXP_SET or "ahli",
        "temperatures": {"stage1": 0.1, "stage2": 0.2, "stage3_4": 0.4, "refinement": 0.2, "judge": 0.05},
    }
    RUN_CONFIG_JSON.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")


async def main() -> None:
    parser = argparse.ArgumentParser(description="Run the K1/K2/K3 component experiment.")
    parser.add_argument("--condition", choices=CONDITIONS, action="append", help="Only these conditions (repeatable)")
    parser.add_argument("--case", action="append", help="Only these case_id values (repeatable)")
    parser.add_argument("--parallel", type=int, default=4, help="Cases generated at the same time")
    parser.add_argument("--paired", action="store_true",
                        help="One K3 run without the replacement round; its first-attempt packages are written as K2")
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    logger.setLevel(logging.INFO)
    init_db()
    SET_DIR.mkdir(parents=True, exist_ok=True)
    _write_run_config()

    cases = [c for c in load_cases() if not args.case or c["case_id"] in args.case]
    done = latest_runs()
    slots = asyncio.Semaphore(args.parallel)

    async def run_one(case: dict[str, Any], condition: str) -> None:
        async with slots:
            logger.info("%s %s ...", case["case_id"], condition)
            t0 = time.perf_counter()
            record: dict[str, Any] = {"case_id": case["case_id"], "condition": condition}
            records = [record]
            try:
                qs = await (run_without_rag(case) if condition == "K1" else run_with_rag(case, condition, args.paired))
                record["questions"] = [_record(q) for q in qs]
                if args.paired and condition == "K3":
                    records.append({"case_id": case["case_id"], "condition": "K2",
                                    "questions": [_record(first_attempt(q)) for q in qs], "derived_from": "K3"})
                elif condition == "K3":
                    await asyncio.to_thread(save_to_account, case, qs)
            except Exception as e:
                logger.error("%s %s gagal: %s", case["case_id"], condition, e)
                record["error"] = str(e)
            record["seconds"] = round(time.perf_counter() - t0, 1)
            with GENERATED_JSONL.open("a", encoding="utf-8") as f:
                f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in records)
            logger.info("%s %s selesai dalam %.0f detik", case["case_id"], condition, record["seconds"])

    # Conditions one after another (K2/K3 switch a global setting), cases of one condition in parallel
    for condition in args.condition or (["K1", "K3"] if args.paired else CONDITIONS):
        await asyncio.gather(*[run_one(c, condition) for c in cases if (c["case_id"], condition) not in done])


if __name__ == "__main__":
    asyncio.run(main())
