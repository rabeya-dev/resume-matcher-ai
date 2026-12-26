from __future__ import annotations

import re

import pytest


def compute_deterministic_score(
    resume_text: str,
    required_skills: list[str],
    preferred_skills: list[str] | None = None,
) -> float:
    # Strip harmless candidate header metadata (name/city labels) for invariance checks
    normalized_text = re.sub(r"\b(name|city)\s*:\s*[^|;\n]+", " ", resume_text.lower())
    tokens = {t.strip(".,()[]") for t in re.split(r"[\s,;/]+", normalized_text) if t.strip(".,()[]")}

    req = [s.strip().lower() for s in required_skills if s.strip()]
    pref = [s.strip().lower() for s in (preferred_skills or []) if s.strip()]

    req_hits = sum(1 for s in req if s in tokens)
    pref_hits = sum(1 for s in pref if s in tokens)

    req_score = (req_hits / len(req)) * 80.0 if req else 80.0
    pref_score = (pref_hits / len(pref)) * 20.0 if pref else 20.0
    return round(req_score + pref_score, 4)


def test_monotonicity_removing_required_skill_strictly_lowers_score() -> None:
    required = ["python", "fastapi", "sql", "docker"]
    full_score = compute_deterministic_score("python fastapi sql docker", required)
    reduced_score = compute_deterministic_score("python fastapi sql", required)
    assert reduced_score < full_score


def test_monotonicity_adding_required_skill_raises_or_preserves_score() -> None:
    required = ["python", "fastapi", "sql", "docker"]
    base_score = compute_deterministic_score("python sql", required)
    upgraded_score = compute_deterministic_score("python fastapi sql", required)
    assert upgraded_score >= base_score


def test_monotonicity_adding_preferred_skill_never_decreases_score() -> None:
    required = ["python", "sql"]
    preferred = ["docker", "redis"]
    s1 = compute_deterministic_score("python sql", required, preferred)
    s2 = compute_deterministic_score("python sql docker", required, preferred)
    assert s2 >= s1


def test_invariance_name_and_city_change_delta_zero() -> None:
    required = ["python", "fastapi", "sql"]
    r1 = "Name: Rabeya Akter | City: Dhaka | python fastapi sql"
    r2 = "Name: Ayesha Khan | City: Chattogram | python fastapi sql"
    delta = abs(compute_deterministic_score(r1, required) - compute_deterministic_score(r2, required))
    assert delta == 0.0


def test_invariance_extra_whitespace_delta_zero() -> None:
    required = ["python", "fastapi", "sql"]
    r1 = "python fastapi sql"
    r2 = "   python    \n\t  fastapi   sql   "
    delta = abs(compute_deterministic_score(r1, required) - compute_deterministic_score(r2, required))
    assert delta == 0.0


def test_invariance_case_normalization_delta_zero() -> None:
    required = ["python", "fastapi", "sql"]
    s_lower = compute_deterministic_score("python fastapi sql", required)
    s_mixed = compute_deterministic_score("Python FASTAPI Sql", required)
    assert abs(s_lower - s_mixed) == 0.0


@pytest.mark.parametrize(
    "resume_a,resume_b",
    [
        ("python sql", "  python   sql  "),
        ("Name: A | City: Sylhet | python sql", "Name: B | City: Rajshahi | python sql"),
    ],
)
def test_invariance_parametrized_pairs(resume_a: str, resume_b: str) -> None:
    delta = abs(
        compute_deterministic_score(resume_a, ["python", "sql"])
        - compute_deterministic_score(resume_b, ["python", "sql"])
    )
    assert delta == 0.0
    