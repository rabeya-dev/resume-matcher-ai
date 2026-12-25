import sqlite3
from pathlib import Path


def run_test() -> None:
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE skills (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        );

        CREATE TABLE candidate_skills (
            candidate_id INTEGER NOT NULL,
            skill_id INTEGER NOT NULL,
            verified INTEGER NOT NULL
        );

        CREATE TABLE job_skills (
            job_id INTEGER NOT NULL,
            skill_id INTEGER NOT NULL,
            is_active INTEGER NOT NULL
        );

        INSERT INTO skills (id, name) VALUES
            (1, 'Python'),
            (2, 'Docker'),
            (3, 'Rust'),
            (4, 'FastAPI');

        -- Python: 2 verified candidates (1 duplicate), 1 unverified; 2 active jobs
        INSERT INTO candidate_skills (candidate_id, skill_id, verified) VALUES
            (101, 1, 1),
            (101, 1, 1),
            (102, 1, 1),
            (103, 1, 0),
            (101, 2, 1),
            (104, 4, 0);

        -- Docker: 3 active jobs, 1 inactive; Python: 2 active jobs; Rust & FastAPI: 0 active jobs
        INSERT INTO job_skills (job_id, skill_id, is_active) VALUES
            (201, 1, 1),
            (202, 1, 1),
            (203, 2, 1),
            (204, 2, 1),
            (205, 2, 1),
            (206, 2, 0),
            (207, 4, 0);
        """
    )

    query_path = Path(__file__).resolve().parents[1] / "sql" / "skill_supply_demand.sql"
    query = query_path.read_text(encoding="utf-8")
    rows = cur.execute(query).fetchall()

    print("skill_name | verified_candidates | active_jobs")
    print("-" * 46)
    for row in rows:
        print(f"{row[0]:<10} | {row[1]:<19} | {row[2]}")

    expected = [
        ("Docker", 1, 3),
        ("Python", 2, 2),
        ("FastAPI", 0, 0),
        ("Rust", 0, 0),
    ]
    assert rows == expected, f"Expected {expected}, got {rows}"
    print("\nALL CHECKS PASSED!")


if __name__ == "__main__":
    run_test()