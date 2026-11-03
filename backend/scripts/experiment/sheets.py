"""Teacher sheets and result tables for the research evaluation (Bab 4).

Steps, in order (from backend/):
    uv run python scripts/experiment/build_cases.py --email <akun>  # 1. cases.csv + case material
    uv run python scripts/experiment/run_conditions.py              # 2-3. generate K1/K2/K3
    uv run python scripts/experiment/verify.py                      #      LLM verifier against the case material
    uv run python scripts/experiment/sheets.py score                # 4. ROUGE-L and BERTScore against the case material
    uv run python scripts/experiment/sheets.py bloom-sheet          # 5. coded K3 questions for the Bloom expert
    uv run python scripts/experiment/sheets.py analyze-bloom        # 6. expert Bloom accuracy and confusion matrix
    uv run python scripts/experiment/sheets.py usability-sheet      # 7. observation + SUS recording sheet
    uv run python scripts/experiment/sheets.py analyze-usability    # 8. task success, ease rating, and SUS

Teacher sheets (Excel, plus LaTeX data for the PDFs) are written to Skripsi/lembar_guru.
Sheets need `uv sync --group experiment`; BERTScore also needs `uv sync --group experiment --group bertscore`.
"""

import argparse
import csv
import random
import re
import statistics
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from common import (
    BLOOM_XLSX,
    RATING_KEY_CSV,
    RESULTS_DIR,
    TEX_DATA_DIR,
    USABILITY_XLSX,
    latest_runs,
    load_cases,
    load_materials,
    write_csv,
)
from metrics import bertscore_multi, mean, rouge_l_multi, summarize, sus_grade, sus_score

TASKS = [f"Tugas {i}" for i in range(1, 7)]


# ── xlsx helpers ──

def _workbook():
    try:
        from openpyxl import Workbook
    except ImportError as e:
        raise SystemExit("openpyxl belum terpasang: uv sync --group experiment") from e
    return Workbook()


def _load_workbook(path: Path):
    from openpyxl import load_workbook

    if not path.exists():
        raise SystemExit(f"{path} belum ada.")
    return load_workbook(path, data_only=True)


def _sheet(wb, title: str, headers: list[str], widths: list[int]):
    from openpyxl.styles import Alignment, Font, PatternFill

    ws = wb.create_sheet(title)
    ws.append(headers)
    for cell, width in zip(ws[1], widths, strict=True):
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="DDDDDD")
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[cell.column_letter].width = width
    ws.freeze_panes = "A2"
    return ws


def _wrap_rows(ws) -> None:
    from openpyxl.styles import Alignment

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")


def _dropdown(ws, column_letter: str, last_row: int, values: list[Any]) -> None:
    from openpyxl.worksheet.datavalidation import DataValidation

    dv = DataValidation(type="list", formula1='"' + ",".join(str(v) for v in values) + '"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{column_letter}2:{column_letter}{max(last_row, 2)}")


def _instructions(wb, lines: list[str]) -> None:
    ws = wb.active
    ws.title = "Petunjuk"
    ws.column_dimensions["A"].width = 110
    for line in lines:
        ws.append([line])
    _wrap_rows(ws)


def _rows(path: Path, sheet: str) -> list[dict[str, Any]]:
    ws = _load_workbook(path)[sheet]
    values = list(ws.iter_rows(values_only=True))
    headers = [str(h) for h in values[0]]
    return [dict(zip(headers, row, strict=False)) for row in values[1:] if any(v not in (None, "") for v in row)]


# ── 2. Generated questions ──

def _generated_items(cases: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    items = []
    for (case_id, condition), run in sorted(latest_runs().items()):
        if case_id not in cases:
            continue
        for no, q in enumerate(run.get("questions", []), 1):
            items.append({"case_id": case_id, "source": condition, "no": no, **q})
    if not items:
        raise SystemExit("Belum ada hasil generasi. Jalankan scripts/experiment/run_conditions.py.")
    return items


def _save(wb, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    print(f"  -> {path}")


def _rating_materials(items: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Case material plus every chunk a generated question came from, so raters see all the source text."""
    from app.core.database import get_session
    from app.models.db_models import Chunk
    from app.services.generation.planner import source_reference
    from app.services.retrieval.retriever import chunk_dict

    materials = {cid: list(ms) for cid, ms in load_materials().items()}
    with get_session() as db:
        for item in items:
            shown = materials.setdefault(item["case_id"], [])
            chunk_id = item.get("chunk_id")
            if chunk_id and all(m["chunk_id"] != chunk_id for m in shown) and (chunk := db.get(Chunk, chunk_id)):
                c = chunk_dict(chunk)
                shown.append({"chunk_id": c["id"], "sumber": source_reference(c),
                              "halaman": c["metadata"].get("page_number"), "teks": c["text"]})
    for shown in materials.values():
        shown.sort(key=lambda m: m.get("halaman") or 0)
    return materials


# ── LaTeX data for the printable sheets (templates in Skripsi/lembar_guru) ──

_TEX_ESCAPE = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
               "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def _tex(text: Any) -> str:
    # PDF extraction leaves control and private-use characters the font cannot draw
    text = "".join(ch for ch in str(text or "") if ch.isspace() or not unicodedata.category(ch).startswith("C"))
    # Some book fonts map letters to byte-swapped code points (U+6600 for "f"); swap them back
    text = "".join(chr(ord(ch) >> 8) if ord(ch) & 0xFF == 0 and 0x20 < ord(ch) >> 8 < 0x7F else ch for ch in text)
    return "".join(_TEX_ESCAPE.get(ch, ch) for ch in " ".join(text.split()))


BLOOM_NAMES = {"C1": "Mengingat", "C2": "Memahami", "C3": "Mengaplikasikan", "C4": "Menganalisis"}


def bloom_label(level: str) -> str:
    """'C2' -> 'C2 -- Memahami', so the sheets never show a bare code."""
    code = (level or "")[:2].upper()
    return f"{code} -- {BLOOM_NAMES[code]}" if code in BLOOM_NAMES else level


def _source_label(source: str) -> str:
    return source.replace("(Hal. ", "(halaman ")


def _tex_case(case: dict[str, Any], materials: list[dict[str, Any]]) -> str:
    number = int(re.sub(r"\D", "", case["case_id"]) or 0)
    fields = [number, case.get("kelas"), case.get("mapel"), case.get("bab"), case["topik"],
              case.get("halaman"), bloom_label(case["bloom_level"])]
    lines = [r"\kasus" + "".join(f"{{{_tex(f)}}}" for f in fields)]
    if len(materials) > 1:
        lines.append(rf"\catatanmateri{{{len(materials)}}}")
    lines += [
        rf"\materi{{{f'Potongan materi {k} dari {len(materials)}: ' if len(materials) > 1 else ''}"
        rf"{_tex(_source_label(m['sumber']))}}}{{{_tex(m['teks'])}}}"
        for k, m in enumerate(materials, 1)
    ]
    return "\n".join(lines)


def _write_tex(path: Path, parts: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("% Dibuat oleh scripts/experiment/sheets.py; jangan diedit\n" + "\n".join(parts) + "\n",
                    encoding="utf-8")
    print(f"  -> {path}")


# ── 4. ROUGE-L and BERTScore ──

def _status_label(item: dict[str, Any]) -> str:
    """The three output statuses of the app; K1 is not validated."""
    if item.get("status") == "final":
        return "lolos_setelah_perbaikan" if item.get("refinement_count") else "lolos_tanpa_perbaikan"
    if item.get("status") == "needs_review":
        return "memerlukan_tinjauan"
    return item.get("status") or ""


def score(args: argparse.Namespace) -> None:
    """Closeness to the case material: ROUGE-L precision of the answer (how much of it is the book's wording)
    and BERTScore of question + answer. Precision, not F1: the material is far longer than any answer."""
    cases = {c["case_id"]: c for c in load_cases()}
    materials = load_materials()
    items = [i for i in _generated_items(cases) if materials.get(i["case_id"])]
    ref_texts = [[materials[i["case_id"]][0]["teks"]] for i in items]

    rows = []
    for item, references in zip(items, ref_texts, strict=True):
        rl = rouge_l_multi(item.get("answer") or "", references)
        case = cases[item["case_id"]]
        rows.append({
            "case_id": item["case_id"], "kondisi": item["source"], "no": item["no"], "mapel": case.get("mapel"),
            "kelas": case.get("kelas"), "bloom": case["bloom_level"], "tipe": item.get("question_type"),
            "status": _status_label(item), "rouge_l_p": round(rl["precision"], 4), "rouge_l_r": round(rl["recall"], 4),
            "rouge_l_f1": round(rl["f1"], 4), "soal_sistem": item["question"], "jawaban": item.get("answer"),
        })

    metrics = ["rouge_l_p"]
    if not args.no_bertscore:
        bs = bertscore_multi([f"{i['question']} {i.get('answer') or ''}" for i in items], ref_texts, args.bert_model, args.bert_layers,
                             args.bert_idf, args.bert_rescale)
        for row, s in zip(rows, bs, strict=True):
            row.update({"bertscore_p": round(s["precision"], 4), "bertscore_r": round(s["recall"], 4),
                        "bertscore_f1": round(s["f1"], 4)})
        metrics.append("bertscore_p")
        print(f"BERTScore: model={args.bert_model}, layer={args.bert_layers or 'default'}, "
              f"idf={args.bert_idf}, rescale={args.bert_rescale}")

    write_csv(RESULTS_DIR / "metrik_per_soal.csv", rows)
    for name, keys in [("kondisi", ["kondisi"]), ("kondisi_bloom", ["kondisi", "bloom"]),
                       ("kondisi_mapel", ["kondisi", "mapel"]), ("kondisi_tipe", ["kondisi", "tipe"])]:
        write_csv(RESULTS_DIR / f"metrik_per_{name}.csv", summarize(rows, keys, metrics))
    status = Counter((r["kondisi"], r["status"]) for r in rows)
    write_csv(RESULTS_DIR / "status_validasi_per_kondisi.csv",
              [{"kondisi": k, "status": s, "n": n} for (k, s), n in sorted(status.items())])


# ── 5. Bloom classification sheet for the expert ──

def bloom_sheet(args: argparse.Namespace) -> None:
    """Coded K3 questions for the expert: the printable PDF (data/penilaian.tex) and an entry sheet."""
    cases = {c["case_id"]: c for c in load_cases()}
    items = [i for i in _generated_items(cases) if i["source"] == "K3"]
    if RATING_KEY_CSV.exists():
        # Codes may already be printed on the expert's sheet, so never renumber them
        with RATING_KEY_CSV.open(encoding="utf-8-sig", newline="") as f:
            codes = {(r["case_id"], r["sumber"], int(r["no"])): r["kode_soal"] for r in csv.DictReader(f)}
        for item in items:
            item["code"] = codes[(item["case_id"], item["source"], item["no"])]
    else:
        rng = random.Random(args.seed)
        for item, code in zip(items, rng.sample(range(1, 10 * len(items)), len(items)), strict=True):
            item["code"] = f"S{code:04d}"
        write_csv(RATING_KEY_CSV, [
            {"kode_soal": i["code"], "case_id": i["case_id"], "sumber": i["source"], "no": i["no"],
             "tipe": i.get("question_type"), "pertanyaan": i["question"]}
            for i in items
        ])

    # Entry sheet: the researcher copies the expert's ticks from the PDF into 'Bloom Ahli'
    wb = _workbook()
    _instructions(wb, ["REKAP KLASIFIKASI BLOOM OLEH AHLI",
                       "Salin centang ahli dari lembar cetak ke kolom 'Bloom Ahli' (C1, C2, C3, atau C4)."])
    ws = _sheet(wb, "Klasifikasi", ["Kode Soal", "Kode Kasus", "Pertanyaan", "Jawaban Ideal", "Bloom Ahli", "Alasan"],
                [10, 10, 50, 50, 12, 40])
    for item in sorted(items, key=lambda i: i["case_id"]):
        ws.append([item["code"], item["case_id"], item["question"], item.get("answer"), "", ""])
    _wrap_rows(ws)
    _dropdown(ws, "E", ws.max_row, list(BLOOM_NAMES))
    _save(wb, BLOOM_XLSX)

    materials = _rating_materials(items)
    parts = []
    for case_id in sorted(cases):
        group = [i for i in items if i["case_id"] == case_id]
        if group:
            parts.append(_tex_case(cases[case_id], materials.get(case_id, [])))
        parts += [rf"\soal{{{i['code']}}}{{{_tex((i.get('question_type') or '').replace('_', ' '))}}}"
                  rf"{{{_tex(i['question'])}}}{{{_tex(i.get('answer'))}}}" for i in group]
    _write_tex(TEX_DATA_DIR / "penilaian.tex", parts)
    print(f"Kunci kode soal (jangan dibagikan): {RATING_KEY_CSV}")


# ── 6. Bloom classification analysis ──

def analyze_bloom(_: argparse.Namespace) -> None:
    with RATING_KEY_CSV.open(encoding="utf-8-sig", newline="") as f:
        key = {r["kode_soal"]: r for r in csv.DictReader(f)}
    cases = {c["case_id"]: c for c in load_cases()}
    rows = []
    for row in _rows(BLOOM_XLSX, "Klasifikasi"):
        expert = str(row.get("Bloom Ahli") or "").strip().upper()[:2]
        if expert not in BLOOM_NAMES:
            continue
        target = cases[key[str(row["Kode Soal"])]["case_id"]]["bloom_level"][:2].upper()
        rows.append({"kode_soal": row["Kode Soal"], "target": target, "ahli": expert, "sesuai": int(target == expert),
                     "selisih_tingkat": int(expert[1]) - int(target[1])})
    if not rows:
        raise SystemExit(f"Kolom 'Bloom Ahli' di {BLOOM_XLSX} belum diisi.")
    print(f"{len(rows)} dari {len(key)} soal sudah diklasifikasikan.")
    write_csv(RESULTS_DIR / "bloom_per_soal.csv", rows)
    summary = summarize(rows, ["target"], ["sesuai"])
    summary.append({"target": "Total", "n": len(rows), "sesuai": round(mean([r["sesuai"] for r in rows]), 4)})
    write_csv(RESULTS_DIR / "bloom_ahli.csv", summary)  # mean of `sesuai` = accuracy
    pairs = Counter((r["target"], r["ahli"]) for r in rows)
    write_csv(RESULTS_DIR / "bloom_confusion.csv",
              [{"target": t, **{a: pairs[(t, a)] for a in BLOOM_NAMES}} for t in BLOOM_NAMES])


# ── 7-8. Usability ──

SUS_ITEMS = [
    "Saya berpikir akan sering menggunakan aplikasi ini.",
    "Saya merasa aplikasi ini terlalu rumit.",
    "Saya merasa aplikasi ini mudah digunakan.",
    "Saya membutuhkan bantuan orang yang ahli teknis untuk dapat menggunakan aplikasi ini.",
    "Saya merasa fitur-fitur pada aplikasi ini terintegrasi dengan baik.",
    "Saya merasa terdapat terlalu banyak ketidakkonsistenan pada aplikasi ini.",
    "Saya kira kebanyakan orang akan cepat mempelajari cara menggunakan aplikasi ini.",
    "Saya merasa aplikasi ini sangat merepotkan untuk digunakan.",
    "Saya merasa sangat percaya diri ketika menggunakan aplikasi ini.",
    "Saya perlu mempelajari banyak hal sebelum dapat menggunakan aplikasi ini.",
]
# Bagian E of the teacher questionnaire (Lampiran kuesioner usability guru), same 1-5 scale
BENEFIT_ITEMS = [
    "Soal yang dihasilkan aplikasi sesuai dengan materi pada buku pelajaran.",
    "Bahasa pada soal yang dihasilkan sesuai untuk siswa SD.",
    "Kunci jawaban dan sumber materi yang ditampilkan memudahkan saya memeriksa soal.",
    "Aplikasi ini dapat menghemat waktu saya dalam menyusun soal.",
    "Saya bersedia memakai soal dari aplikasi ini setelah saya periksa terlebih dahulu.",
]
STATUS = ["Berhasil tanpa bantuan", "Berhasil dengan bantuan", "Gagal atau menyerah"]
EASE = "Nilai Kemudahan (1-7)"
OBS_HEADERS = ["Responden", "Tugas", "Status", "Waktu Interaksi (detik)", "Waktu Tunggu Sistem (detik)",
               "Jumlah Kesalahan", EASE, "Catatan"]
SUS_SHEET = "System Usability Scale"


def _statements(n: int) -> list[str]:
    return [f"Pernyataan {i}" for i in range(1, n + 1)]


def usability_sheet(args: argparse.Namespace) -> None:
    wb = _workbook()
    _instructions(wb, [
        "LEMBAR REKAP UJI USABILITY (diisi peneliti dari lembar observasi dan kuesioner guru)",
        "",
        "Lembar 'Observasi': pilih status dari daftar pada sel (berhasil tanpa bantuan, berhasil dengan bantuan,",
        "atau gagal atau menyerah). Waktu interaksi dihitung tanpa waktu tunggu pemrosesan aplikasi.",
        "Nilai kemudahan: 1 = sangat sulit sampai 7 = sangat mudah.",
        f"Lembar '{SUS_SHEET}' dan 'Kebermanfaatan': 1 = sangat tidak setuju, 2 = tidak setuju, 3 = netral,",
        "4 = setuju, 5 = sangat setuju. Isi setiap pernyataan ada pada lembar 'Daftar Pernyataan'.",
    ])
    respondents = [f"Responden {i}" for i in range(1, args.respondents + 1)]
    obs = _sheet(wb, "Observasi", OBS_HEADERS, [13, 9, 24, 14, 14, 12, 12, 40])
    for r in respondents:
        for t in TASKS:
            obs.append([r, t, "", "", "", "", "", ""])
    _dropdown(obs, "C", obs.max_row, STATUS)
    _dropdown(obs, "G", obs.max_row, list(range(1, 8)))
    for title, n in ((SUS_SHEET, len(SUS_ITEMS)), ("Kebermanfaatan", len(BENEFIT_ITEMS))):
        ws = _sheet(wb, title, ["Responden", *_statements(n)], [13, *[12] * n])
        for r in respondents:
            ws.append([r, *[""] * n])
        for col in range(2, n + 2):
            _dropdown(ws, ws.cell(row=1, column=col).column_letter, ws.max_row, [1, 2, 3, 4, 5])
    items = _sheet(wb, "Daftar Pernyataan", ["Bagian", "Nomor", "Pernyataan"], [24, 8, 90])
    for section, texts in ((SUS_SHEET, SUS_ITEMS), ("Kebermanfaatan", BENEFIT_ITEMS)):
        for i, text in enumerate(texts, 1):
            items.append([section, i, text])
    _save(wb, USABILITY_XLSX)


def analyze_usability(_: argparse.Namespace) -> None:
    obs = [r for r in _rows(USABILITY_XLSX, "Observasi") if r.get("Status")]
    task_rows = []
    for t in TASKS:
        rows = [r for r in obs if r["Tugas"] == t]
        if not rows:
            continue

        def avg(col: str, rows: list[dict[str, Any]] = rows) -> float:
            return round(mean([float(r[col]) for r in rows if r.get(col) not in (None, "")]), 2)

        task_rows.append({
            "tugas": t, "n": len(rows),
            "berhasil_mandiri_persen": round(100 * sum(r["Status"] == STATUS[0] for r in rows) / len(rows), 1),
            "berhasil_total_persen": round(100 * sum(r["Status"] in STATUS[:2] for r in rows) / len(rows), 1),
            "rerata_waktu_interaksi_detik": avg("Waktu Interaksi (detik)"),
            "rerata_waktu_tunggu_detik": avg("Waktu Tunggu Sistem (detik)"),
            "rerata_kesalahan": avg("Jumlah Kesalahan"),
            "rerata_nilai_kemudahan": avg(EASE),
        })
    write_csv(RESULTS_DIR / "usability_per_tugas.csv", task_rows)

    sus_rows = []
    for row in _rows(USABILITY_XLSX, SUS_SHEET):
        answers = [row.get(c) for c in _statements(len(SUS_ITEMS))]
        if any(a in (None, "") for a in answers):
            continue
        s = sus_score([int(a) for a in answers])
        sus_rows.append({"responden": row["Responden"], **dict(zip(_statements(len(SUS_ITEMS)), answers, strict=True)),
                         "skor_sus": s, "grade": sus_grade(s)})
    if sus_rows:
        scores = [r["skor_sus"] for r in sus_rows]
        avg_sus = mean(scores)
        sus_rows.append({"responden": "Rerata", "skor_sus": round(avg_sus, 2), "grade": sus_grade(avg_sus),
                         "sd": round(statistics.stdev(scores), 2) if len(scores) > 1 else ""})
    write_csv(RESULTS_DIR / "usability_sus.csv", sus_rows)

    benefit = _rows(USABILITY_XLSX, "Kebermanfaatan")
    write_csv(RESULTS_DIR / "usability_kebermanfaatan.csv", [
        {"pernyataan": f"{col}: {text}", "n": len(vals), "rerata": round(mean(vals), 2)}
        for col, text in zip(_statements(len(BENEFIT_ITEMS)), BENEFIT_ITEMS, strict=True)
        for vals in [[float(r[col]) for r in benefit if r.get(col) not in (None, "")]]
    ])


def main() -> None:
    parser = argparse.ArgumentParser(description="Teacher sheets and result tables for the research evaluation.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("score")
    p.add_argument("--no-bertscore", action="store_true", help="Only ROUGE-L (no torch needed)")
    p.add_argument("--bert-model", default="bert-base-multilingual-cased")
    p.add_argument("--bert-layers", type=int, default=None, help="Default: the layer bert-score recommends")
    p.add_argument("--bert-idf", action="store_true")
    p.add_argument("--bert-rescale", action="store_true", help="Rescale with baseline (only if one exists for 'id')")
    p.set_defaults(fn=score)
    p = sub.add_parser("bloom-sheet")
    p.add_argument("--seed", type=int, default=2026, help="Only used when no code key exists yet")
    p.set_defaults(fn=bloom_sheet)
    sub.add_parser("analyze-bloom").set_defaults(fn=analyze_bloom)
    p = sub.add_parser("usability-sheet")
    p.add_argument("--respondents", type=int, default=5)
    p.set_defaults(fn=usability_sheet)
    sub.add_parser("analyze-usability").set_defaults(fn=analyze_usability)
    args = parser.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
