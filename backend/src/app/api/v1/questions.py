"""Questions API: question bank listing and per-question audit detail."""

from typing import Any

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy.orm import Session, defer

from app.api.deps import DbDep, OwnerDep
from app.models.db_models import ChatSession, Chunk, Document, Question, ValidationLog
from app.schemas.api_schemas import (
    DeleteQuestionsRequest,
    QuestionDetailResponse,
    QuestionResponse,
    UsedChunkResponse,
    ValidationLogResponse,
)
from app.services.chat.state_manager import ChatStateManager, session_questions

router = APIRouter(prefix="/questions", tags=["questions"])


def _common_fields(q: Question) -> dict[str, Any]:
    """Fields shared by the list and detail responses (JSON columns are parsed by the response validators)."""
    return {
        "id": q.id,
        "session_id": q.session_id,
        "question_type": q.question_type or "esai",
        "question_text": q.question_text,
        "answer_key": q.answer_key,
        "explanation": q.explanation,
        "source_reference": q.source_reference,
        "bloom_level": q.bloom_level,
        "status": q.status,
        "refinement_count": q.refinement_count,
        "revision_count": q.revision_count or 0,
        "knowledge_point": q.knowledge_point,
        "grounding_evidence": q.grounding_evidence,
        "quality_warnings": q.quality_warnings,
    }


def _used_chunks(db: Session, c_ids: list[str]) -> list[UsedChunkResponse]:
    """Chunks referenced by a question, in the stored order (own chunk first)."""
    if not c_ids:
        return []
    chunk_map = {c.id: c for c in db.query(Chunk).filter(Chunk.id.in_(c_ids)).all()}
    return [
        UsedChunkResponse.model_validate({
            "id": chk.id,
            "document_id": chk.document_id,
            "text": chk.text,
            "category": chk.category,
            "section_heading": chk.section_heading,
            "chapter": chk.chapter,
            "page_number": chk.page_number or 1,
            "chunk_index": chk.chunk_index or 0,
            "section_type": chk.section_type or "materi_pokok",
        })
        for cid in c_ids
        if (chk := chunk_map.get(cid)) is not None
    ]


@router.post("/delete")
def delete_questions(data: DeleteQuestionsRequest, owner: OwnerDep, db: DbDep):
    """Bulk-delete the requester's questions (with their validation logs); ids of others are ignored."""
    owned = (
        db.query(Question)
        .join(ChatSession, Question.session_id == ChatSession.id)
        .filter(Question.id.in_(data.ids), owner.clause(ChatSession))
        .all()
    )
    # Old numbers per session, before deleting: chat commands ("soal nomor 3") count a session's questions in order
    deleted_ids = {q.id for q in owned}
    old_numbers: dict[str, list[int]] = {}
    for sid in {q.session_id for q in owned}:
        old_numbers[sid] = [n for n, q in enumerate(session_questions(db, sid), 1) if q.id in deleted_ids]

    for q in owned:
        db.delete(q)  # ORM delete so the validation_logs cascade runs
    db.flush()
    # Tell each affected chat that its earlier summaries now number the questions differently
    for sid, numbers in old_numbers.items():
        ChatStateManager(sid, db).add_message("assistant", _renumber_notice(numbers, len(session_questions(db, sid))))
    db.commit()
    return {"deleted": len(owned)}


def _renumber_notice(numbers: list[int], remaining: int) -> str:
    listed = ", ".join(f"#{n}" for n in numbers)
    return (
        f"{len(numbers)} soal dihapus dari Bank Soal (sebelumnya soal {listed}). "
        f"Sesi ini sekarang berisi {remaining} soal dan nomornya sudah diperbarui, "
        "jadi nomor pada pesan-pesan sebelumnya mungkin tidak berlaku lagi. "
        'Lihat panel "Soal di sesi ini" untuk nomor terbaru.'
    )


@router.get("/{question_id}", response_model=QuestionDetailResponse)
def get_question(question_id: str, owner: OwnerDep, db: DbDep):
    """Get question detail with multi-stage prompt traces, source chunks, and validation logs."""
    q = (
        db.query(Question)
        .join(ChatSession, Question.session_id == ChatSession.id)
        .filter(Question.id == question_id, owner.clause(ChatSession))
        .first()
    )
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    logs = (
        db.query(ValidationLog)
        .filter(ValidationLog.question_id == question_id)
        .order_by(ValidationLog.created_at.asc())
        .all()
    )

    return QuestionDetailResponse.model_validate({
        **_common_fields(q),
        "prompt_traces": q.prompt_traces,
        "validation_logs": [ValidationLogResponse.model_validate(log) for log in logs],
        "used_chunks": _used_chunks(db, q.chunk_id_list),
    })


@router.get("/", response_model=list[QuestionResponse])
def list_questions(
    owner: OwnerDep,
    db: DbDep,
    session_id: str | None = Query(None),
    document_id: str | None = Query(None),
):
    """List questions, filterable by session_id and/or document_id (the book the session was opened on)."""
    query = (
        db.query(Question, ChatSession.document_id, Document.filename)
        .options(defer(Question.prompt_traces))
        .join(ChatSession, Question.session_id == ChatSession.id)
        .outerjoin(Document, ChatSession.document_id == Document.id)
        .filter(owner.clause(ChatSession))
    )
    if session_id:
        query = query.filter(Question.session_id == session_id)
    if document_id:
        query = query.filter(ChatSession.document_id == document_id)
    # Exact reverse of the session numbering (state_manager.session_questions), ties broken by id
    rows = query.order_by(Question.created_at.desc(), Question.id.desc()).all()

    return [
        QuestionResponse.model_validate({
            **_common_fields(q),
            "document_id": doc_id,
            "document_filename": doc_filename,
        })
        for q, doc_id, doc_filename in rows
    ]
