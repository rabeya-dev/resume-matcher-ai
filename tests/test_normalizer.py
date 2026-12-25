"""Unit tests for canonical skill extraction and normalization."""

from src.matcher.taxonomy.normalizer import extract_skills, load_taxonomy


def test_taxonomy_meets_size_requirement():
    taxonomy = load_taxonomy()
    total_aliases = sum(len(v) for v in taxonomy.values())
    assert len(taxonomy) >= 60, f"Expected >= 60 canonical skills, got {len(taxonomy)}"
    assert total_aliases >= 80, f"Expected >= 80 aliases, got {total_aliases}"


def test_empty_text_returns_empty_lists():
    assert extract_skills("") == {"canonical_skills": [], "matched_aliases": []}


def test_whitespace_only_returns_empty_lists():
    assert extract_skills("   \n\t  ") == {"canonical_skills": [], "matched_aliases": []}


def test_none_input_returns_empty_lists():
    assert extract_skills(None) == {"canonical_skills": [], "matched_aliases": []}  # type: ignore[arg-type]


def test_go_does_not_match_google_or_good():
    result = extract_skills("Used Google Sheets, Google Analytics, and demonstrated good leadership.")
    assert "go" not in result["canonical_skills"]


def test_go_matches_standalone_go_and_golang():
    res_go = extract_skills("Built microservices in Go and Docker.")
    assert "go" in res_go["canonical_skills"]
    assert "docker" in res_go["canonical_skills"]

    res_golang = extract_skills("Experience with Golang APIs.")
    assert "go" in res_golang["canonical_skills"]


def test_r_does_not_match_react_or_rest():
    result = extract_skills("Built dashboards with React, Redux, and REST APIs.")
    assert "r" not in result["canonical_skills"]
    assert "react" in result["canonical_skills"]


def test_r_matches_standalone_r():
    result = extract_skills("Statistical modeling using Python, R, and SQL.")
    assert "r" in result["canonical_skills"]
    assert "python" in result["canonical_skills"]
    assert "sql" in result["canonical_skills"]


def test_cpp_matches_punctuation():
    result = extract_skills("Low-latency engine written in C++ and Rust.")
    assert "cpp" in result["canonical_skills"]
    assert "C++" in result["matched_aliases"]


def test_csharp_matches_punctuation():
    result = extract_skills("Backend development with C# and .NET Core.")
    assert "csharp" in result["canonical_skills"]
    assert "dotnet" in result["canonical_skills"]


def test_dotnet_does_not_match_plain_net():
    result = extract_skills("Managed net profit growth and neural net experiments.")
    assert "dotnet" not in result["canonical_skills"]


def test_nodejs_aliases_normalize():
    res = extract_skills("Skills: NodeJS, Node.js, node js")
    assert res["canonical_skills"] == ["nodejs"]
    assert len(res["matched_aliases"]) == 3


def test_vue_and_sklearn_aliases_normalize():
    res = extract_skills("Frontend: Vue 3, Vue.js. ML: sklearn, scikit-learn.")
    assert "vue" in res["canonical_skills"]
    assert "scikit-learn" in res["canonical_skills"]


def test_duplicates_are_deduplicated_and_sorted():
    res = extract_skills("Python, python3, PYTHON, py, PyTorch, torch, Docker, docker")
    assert res["canonical_skills"] == ["docker", "python", "pytorch"]
    assert res["canonical_skills"] == sorted(set(res["canonical_skills"]))


def test_c_does_not_match_cpp_or_csharp_or_css():
    res = extract_skills("Worked with C++, C#, and CSS.")
    assert "c" not in res["canonical_skills"]
    assert "cpp" in res["canonical_skills"]
    assert "csharp" in res["canonical_skills"]
    assert "css" in res["canonical_skills"]


def test_postgres_and_k8s_aliases():
    res = extract_skills("Deployed Fast API service on K8s with Postgres database.")
    assert res["canonical_skills"] == ["fastapi", "kubernetes", "postgresql"]


def test_case_insensitivity_and_mixed_punctuation():
    res = extract_skills("Tech stack: (scikit-learn), [PyTorch], Docker/Kubernetes, PostgreSQL;")
    assert res["canonical_skills"] == ["docker", "kubernetes", "postgresql", "pytorch", "scikit-learn"]


def test_custom_taxonomy_override():
    custom = {"custom-ml": ["magicml", "m-ml"]}
    res = extract_skills("Trained models with MagicML and m-ml.", taxonomy=custom)
    assert res["canonical_skills"] == ["custom-ml"]
    assert res["matched_aliases"] == ["MagicML", "m-ml"]