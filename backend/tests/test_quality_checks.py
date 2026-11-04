"""Tests for post-generation quality heuristics."""

from app.services.validation.quality_checks import validate_answer_quality


def test_short_essay_answer_flagged():
    """Essay questions with answer under 5 words should be flagged."""
    q = {
        "question": "Jelaskan proses fotosintesis?",
        "question_type": "esai",
        "answer": "Proses tumbuhan",  # 2 words
    }
    issues = validate_answer_quality(q)
    assert any("terlalu pendek" in issue for issue in issues)


def test_long_isian_answer_flagged():
    """Short answer with answer over 25 words should be flagged."""
    long_ans = " ".join(["kata"] * 26)
    q = {
        "question": "Sebutkan nama ibu kota Indonesia?",
        "question_type": "isian_singkat",
        "answer": long_ans,
    }
    issues = validate_answer_quality(q)
    assert any("terlalu panjang" in issue for issue in issues)


def test_missing_question_mark_flagged():
    """Questions without ending question mark or exclamation mark should be flagged."""
    q = {
        "question": "Sebutkan 3 jenis hewan mamalia",
        "question_type": "esai",
        "answer": "Kucing, anjing, dan sapi merupakan contoh hewan mamalia yang melahirkan.",
    }
    issues = validate_answer_quality(q)
    assert any("tidak diakhiri tanda tanya" in issue for issue in issues)


def test_valid_question_no_issues():
    """Well-formed questions should pass quality checks with 0 issues."""
    q = {
        "question": "Jelaskan fungsi akar pada tumbuhan bagi kelangsungan hidupnya?",
        "question_type": "esai",
        "answer": "Akar berfungsi menyerap air dan unsur hara dari dalam tanah serta menopang berdirinya tumbuhan.",
    }
    issues = validate_answer_quality(q)
    assert len(issues) == 0


def test_reference_to_unseen_instructions_flagged():
    from app.services.validation.quality_checks import find_clarity_issue

    assert find_clarity_issue("Berapa jarak awal dalam permainan tendang bola berdasarkan petunjuk yang diberikan?")
    assert find_clarity_issue("Apa yang dilakukan sesuai aturan yang ada pada permainan bola target?")
    assert find_clarity_issue("Mengapa sikap pasang penting dalam pencak silat?") is None


def test_reference_to_unseen_explanation_flagged():
    from app.services.validation.quality_checks import find_clarity_issue

    assert find_clarity_issue("Apa itu gaya menurut penjelasan di atas?")
    # A story written in the stem itself may be referred back to
    assert find_clarity_issue("Andi bermain di taman tanpa aturan. Menurut cerita di atas, kegiatan Andi termasuk olahraga apa?") is None


def test_explanation_meta_language_flagged():
    from app.services.validation.quality_checks import find_meta_language

    assert find_meta_language("Menurut petunjuk dalam konteks, langkah pertama adalah mencari pasangan.")
    assert find_meta_language("Semua poin ini ada di grounding evidence.")
    assert find_meta_language("Berdasarkan teks, latihan ini menguatkan bahu.")
    assert find_meta_language("Menurut buku, latihan saling mendorong bahu menguatkan otot bahu.") is None


def test_unexplained_instruction_reference_flagged():
    from app.services.validation.quality_checks import find_clarity_issue

    assert find_clarity_issue("Siapa yang melakukan gerakan sesuai petunjuk latihan dan mengapa?")


def test_same_ask_behind_different_scenario_is_duplicate():
    from app.services.validation.quality_checks import deduplicate_questions

    a = {"question": "Bayangkan kamu ingin mendorong temanmu agar kuat. Posisi tubuh seperti apa yang harus kamu ambil sebelum mulai mendorong?"}
    b = {"question": "Andi ingin mendorong Budi dengan kuat tanpa jatuh. Posisi tubuh seperti apa yang harus Andi ambil sebelum mendorong?"}
    c = {"question": "Andi bersepeda di jalan raya. Mengapa Andi perlu lebih memperhatikan keamanan daripada Budi?"}
    assert deduplicate_questions([a, b, c]) == [a, c]
