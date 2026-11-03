"""Create the experiment account and ingest every textbook PDF of the corpus into it.

A book already ingested for the account (same filename, status ready) is skipped, so the script can be re-run.

Usage (from backend/, with the backend server stopped):
    uv run python scripts/experiment/setup_account.py --email <email> --password <password> --books <folder>
"""

import argparse
import logging
from pathlib import Path

from app.core.database import get_session
from app.core.migrations import init_db
from app.models.db_models import Document, User
from app.services.auth.owner import Owner
from app.services.auth.security import hash_password
from app.services.documents import create_document, delete_documents, remove_document_files
from app.services.ingestion.pipeline import process_document

logger = logging.getLogger("experiment")

# Folder name in the corpus -> subject label shown in the app
SUBJECTS = {"IPAS": "IPAS", "PJOK": "PJOK", "Pendidikan_Pancasila": "Pendidikan Pancasila"}


def ensure_user(email: str, password: str, name: str) -> str:
    with get_session() as db:
        user = db.query(User).filter(User.email == email.lower()).first()
        if user is None:
            user = User(email=email.lower(), name=name, password_hash=hash_password(password))
            db.add(user)
            db.commit()
            logger.info("Akun dibuat: %s", email)
        return user.id


def ingest_books(user_id: str, books_dir: Path) -> None:
    owner = Owner(user_id=user_id)
    for pdf in sorted(books_dir.glob("*/*.pdf")):
        subject = SUBJECTS.get(pdf.parent.name, pdf.parent.name)
        with get_session() as db:
            existing = db.query(Document).filter(owner.clause(Document), Document.filename == pdf.name).all()
            if any(d.status == "ready" for d in existing):
                continue
            # A failed or interrupted earlier attempt is replaced
            removed = delete_documents(db, existing)
            doc = create_document(db, owner, pdf.name, subject, pdf.read_bytes())
            db.commit()
            doc_id, path = doc.id, str(doc.filepath)
        remove_document_files(removed)
        logger.info("Memproses %s ...", pdf.name)
        process_document(doc_id, path)
        with get_session() as db:
            doc = db.get(Document, doc_id)
            logger.info("%s -> %s %s", pdf.name, doc.status if doc else "?", (doc.error_message or "") if doc else "")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the experiment account and ingest the textbook corpus.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--name", default="Hengky Laurencio")
    parser.add_argument("--books", type=Path, required=True, help="Folder with one subfolder of PDFs per subject")
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    logger.setLevel(logging.INFO)
    init_db()
    ingest_books(ensure_user(args.email, args.password, args.name), args.books)


if __name__ == "__main__":
    main()
