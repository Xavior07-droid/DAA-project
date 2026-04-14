"""
Analysis Pipeline Service
=========================
Orchestrates the complete automated hiring pipeline:
  1. Parse all uploaded resumes
  2. Run LCS scoring for each candidate vs job description
  3. Rank & select via Fractional Knapsack
  4. Schedule interviews via Activity Selection
  5. Persist results to SQLite
"""

from __future__ import annotations
import json
import sqlite3
from algorithms.lcs import compute_lcs_score
from algorithms.knapsack import select_top_candidates
from algorithms.activity_selection import schedule_interviews


def run_analysis_pipeline(
    session_id: int,
    job_description: str,
    candidate_ids: list[int],
    db_path: str,
    top_n: int = 5,
) -> dict:
    """
    Execute the full pipeline for a session.

    Parameters
    ----------
    session_id      : DB session id
    job_description : raw JD text
    candidate_ids   : list of candidate ids already saved in DB
    db_path         : path to SQLite database
    top_n           : number of candidates to select

    Returns
    -------
    { "ranked": [...], "schedule": [...] }
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # ── Step 1: Update session status ────────────────────────────────────────
    cur.execute(
        "UPDATE analysis_sessions SET status='running' WHERE id=?",
        (session_id,),
    )
    conn.commit()

    # ── Step 2: Load candidates from DB ──────────────────────────────────────
    placeholders = ",".join("?" * len(candidate_ids))
    rows = cur.execute(
        f"SELECT * FROM candidates WHERE id IN ({placeholders})",
        candidate_ids,
    ).fetchall()

    # ── Step 3: LCS scoring ───────────────────────────────────────────────────
    candidates_for_knapsack = []
    lcs_results = {}

    for row in rows:
        resume_text = row["resume_text"] or ""
        lcs_data = compute_lcs_score(resume_text, job_description)

        lcs_results[row["id"]] = lcs_data

        candidates_for_knapsack.append({
            "candidate_id": row["id"],
            "name"        : row["name"],
            "lcs_score"   : lcs_data["score"],
            "experience"  : row["experience"] or 0,
            "cgpa"        : row["cgpa"] or 0,
        })

    # ── Step 4: Fractional Knapsack ranking ───────────────────────────────────
    ranked = select_top_candidates(candidates_for_knapsack, top_n=top_n)

    # ── Step 5: Persist results ───────────────────────────────────────────────
    result_id_map = {}  # candidate_id -> result_id

    for c in ranked:
        lcs_data = lcs_results.get(c["candidate_id"], {})
        status = "selected" if c["selected"] else "rejected"

        cur.execute(
            """
            INSERT INTO results
                (session_id, candidate_id, lcs_score, knapsack_value,
                 rank, status, matched_keywords)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                c["candidate_id"],
                lcs_data.get("score", 0),
                c["knapsack_value"],
                c["rank"],
                status,
                json.dumps(lcs_data.get("matched_keywords", [])),
            ),
        )
        result_id_map[c["candidate_id"]] = cur.lastrowid

    conn.commit()

    # ── Step 6: Schedule interviews (Activity Selection) ──────────────────────
    schedule_input = [c for c in ranked if c["selected"]]
    schedule = schedule_interviews(schedule_input)

    for slot in schedule:
        cid = slot["candidate_id"]
        cur.execute(
            """
            INSERT INTO interviews
                (session_id, candidate_id, result_id,
                 start_time, end_time, date, slot_index, interviewer)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                cid,
                result_id_map.get(cid),
                slot["start_time"],
                slot["end_time"],
                slot["date"],
                slot["slot_index"],
                slot["interviewer"],
            ),
        )

    conn.commit()

    # ── Step 7: Update session status to done ─────────────────────────────────
    cur.execute(
        "UPDATE analysis_sessions SET status='done' WHERE id=?",
        (session_id,),
    )
    conn.commit()
    conn.close()

    return {
        "session_id": session_id,
        "ranked"    : ranked,
        "schedule"  : schedule,
    }
