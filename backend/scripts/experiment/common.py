"""Files shared by the experiment scripts. Everything lives in backend/data/experiment/ (git-ignored research data)."""

import csv
import json
import os
from pathlib import Path
from typing import Any

EXP_DIR = Path(__file__).resolve().parents[2] / "data" / "experiment"
MATERIALS_JSON = EXP_DIR / "materials.json"
RATING_KEY_CSV = EXP_DIR / "kunci_penilaian.csv"  # which code is which question: never give it to the expert

# EXP_SET=evaluasi points cases, generations, and results at data/experiment/evaluasi/ (the Bab 4 quality run);
# unset keeps data/experiment/ itself, the run whose K3 questions the Bloom expert classifies
EXP_SET = os.environ.get("EXP_SET", "")
SET_DIR = EXP_DIR / EXP_SET if EXP_SET else EXP_DIR
CASES_CSV = SET_DIR / "cases.csv"
GENERATED_JSONL = SET_DIR / "generated.jsonl"
RUN_CONFIG_JSON = SET_DIR / "run_config.json"

# Teacher sheets go next to the thesis (Skripsi/lembar_guru), where the PDF templates live
LEMBAR_DIR = Path(__file__).resolve().parents[4] / "Skripsi" / "lembar_guru"
EXCEL_DIR = LEMBAR_DIR / "excel"
TEX_DATA_DIR = LEMBAR_DIR / "data"
USABILITY_XLSX = EXCEL_DIR / "lembar_rekap_usability.xlsx"
BLOOM_XLSX = EXCEL_DIR / "lembar_klasifikasi_bloom.xlsx"  # the expert's ticks, copied in by the researcher
RESULTS_DIR = SET_DIR / "hasil"

CONDITIONS = ["K1", "K2", "K3"]
CONDITION_LABELS = {
    "K1": "Structured prompt tanpa RAG dan tanpa self-refinement",
    "K2": "Structured prompt dengan RAG tanpa self-refinement",
    "K3": "Structured prompt dengan RAG dan Self-Refinement Loop",
}
CASE_COLUMNS = ["case_id", "document_id", "kelas", "mapel", "bab", "topik", "halaman", "bloom_level", "num_questions"]


def load_cases() -> list[dict[str, Any]]:
    if not CASES_CSV.exists():
        raise SystemExit(f"{CASES_CSV} belum ada. Jalankan dulu: uv run python scripts/experiment/build_cases.py --email <akun>")
    with CASES_CSV.open(encoding="utf-8-sig", newline="") as f:
        cases = [row for row in csv.DictReader(f) if (row.get("case_id") or "").strip()]
    missing = [c["case_id"] for c in cases if not c.get("document_id") or not c.get("bloom_level") or not c.get("topik")]
    if missing:
        raise SystemExit(f"Kasus tanpa document_id/bloom_level/topik: {', '.join(missing)}")
    for c in cases:
        c["num_questions"] = int(c.get("num_questions") or 1)
    return cases


def load_materials() -> dict[str, list[dict[str, Any]]]:
    """Case material written by build_cases.py: {case_id: [{chunk_id, sumber, halaman, teks}]}."""
    return json.loads(MATERIALS_JSON.read_text(encoding="utf-8")) if MATERIALS_JSON.exists() else {}


def load_runs() -> list[dict[str, Any]]:
    if not GENERATED_JSONL.exists():
        return []
    with GENERATED_JSONL.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def latest_runs() -> dict[tuple[str, str], dict[str, Any]]:
    """Last successful run per (case_id, condition); a rerun after an error replaces nothing that succeeded."""
    runs: dict[tuple[str, str], dict[str, Any]] = {}
    for run in load_runs():
        if not run.get("error"):
            runs[(run["case_id"], run["condition"])] = run
    return runs


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"  -> {path}")
