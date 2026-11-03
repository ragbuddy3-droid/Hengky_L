"""Research-evaluation metrics: ROUGE-L, BERTScore, quadratic weighted kappa, and SUS.

Kept apart from the app: none of these scores feed back into validation or self-refinement.
"""

import re
from typing import Any

_WORD = re.compile(r"\w+", re.UNICODE)


def word_tokens(text: str) -> list[str]:
    """Lower-cased word tokens; no stemming, since Indonesian stemmers would change what ROUGE-L measures."""
    return _WORD.findall((text or "").lower())


def _lcs_length(a: list[str], b: list[str]) -> int:
    prev = [0] * (len(b) + 1)
    for x in a:
        curr = [0]
        for j, y in enumerate(b, 1):
            curr.append(prev[j - 1] + 1 if x == y else max(prev[j], curr[j - 1]))
        prev = curr
    return prev[-1]


def rouge_l(candidate: str, reference: str) -> dict[str, float]:
    """ROUGE-L precision, recall, and F1 (beta = 1) between one candidate and one reference."""
    c, r = word_tokens(candidate), word_tokens(reference)
    lcs = _lcs_length(c, r)
    if not lcs:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    p, rec = lcs / len(c), lcs / len(r)
    return {"precision": p, "recall": rec, "f1": 2 * p * rec / (p + rec)}


def rouge_l_multi(candidate: str, references: list[str]) -> dict[str, float]:
    """Best ROUGE-L F1 over the references of a case (a valid question may match any of them)."""
    return max((rouge_l(candidate, r) for r in references), key=lambda s: s["f1"], default=rouge_l("", ""))


def bertscore_multi(
    candidates: list[str], references: list[list[str]], model_type: str, num_layers: int | None,
    idf: bool, rescale: bool, lang: str = "id",
) -> list[dict[str, float]]:
    """Best BERTScore F1 of each candidate over its own references, scored in one batch."""
    from bert_score import score  # optional heavy dependency (torch): uv sync --group experiment

    pairs = [(i, c, r) for i, (c, refs) in enumerate(zip(candidates, references, strict=True)) for r in refs]
    if not pairs:
        return [{"precision": 0.0, "recall": 0.0, "f1": 0.0} for _ in candidates]
    p, r, f = score(
        [c for _, c, _ in pairs], [ref for _, _, ref in pairs],
        model_type=model_type, num_layers=num_layers, idf=idf, rescale_with_baseline=rescale, lang=lang,
    )
    best: list[dict[str, float]] = [{"precision": 0.0, "recall": 0.0, "f1": -1.0} for _ in candidates]
    for (i, _, _), pi, ri, fi in zip(pairs, p.tolist(), r.tolist(), f.tolist(), strict=True):
        if fi > best[i]["f1"]:
            best[i] = {"precision": pi, "recall": ri, "f1": fi}
    return [b if b["f1"] >= 0 else {"precision": 0.0, "recall": 0.0, "f1": 0.0} for b in best]


def sus_score(answers: list[int]) -> float:
    """SUS 0-100 from ten 1-5 answers: odd items contribute (x - 1), even items (5 - x), times 2.5."""
    if len(answers) != 10 or any(not 1 <= x <= 5 for x in answers):
        raise ValueError("SUS needs ten answers on a 1-5 scale")
    return 2.5 * sum((x - 1) if i % 2 == 0 else (5 - x) for i, x in enumerate(answers))


# Sauro & Lewis curved grading scale for SUS
_SUS_GRADES = [(84.1, "A+"), (80.8, "A"), (78.9, "A-"), (77.2, "B+"), (74.1, "B"), (72.6, "B-"),
               (71.1, "C+"), (65.0, "C"), (62.7, "C-"), (51.7, "D")]


def sus_grade(score: float) -> str:
    return next((g for limit, g in _SUS_GRADES if score >= limit), "F")


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else float("nan")


def summarize(rows: list[dict[str, Any]], group_keys: list[str], value_keys: list[str]) -> list[dict[str, Any]]:
    """Mean of `value_keys` per combination of `group_keys`, with the row count as `n`."""
    groups: dict[tuple, list[dict[str, Any]]] = {}
    for row in rows:
        groups.setdefault(tuple(row[k] for k in group_keys), []).append(row)
    return [
        {**dict(zip(group_keys, key, strict=True)), "n": len(items),
         **{v: round(mean([float(i[v]) for i in items]), 4) for v in value_keys}}
        for key, items in sorted(groups.items())
    ]
