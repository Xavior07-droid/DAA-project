"""
Candidates Route — /api/candidates
"""
import json
import sqlite3
from flask import Blueprint, jsonify, request, current_app

candidates_bp = Blueprint("candidates", __name__)


@candidates_bp.route("/candidates", methods=["GET"])
def list_candidates():
    """GET /api/candidates?session_id=<id>&search=<query>&status=<selected|rejected>"""
    session_id = request.args.get("session_id")
    search = request.args.get("search", "").lower()
    status_filter = request.args.get("status", "")

    db_path = current_app.config["DATABASE"]
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    query = """
        SELECT
            c.id, c.name, c.email, c.phone, c.skills, c.education,
            c.experience, c.cgpa, c.file_name,
            r.lcs_score, r.knapsack_value, r.rank, r.status,
            r.matched_keywords, r.id as result_id,
            i.start_time, i.end_time, i.date as interview_date, i.interviewer
        FROM candidates c
        LEFT JOIN results r ON r.candidate_id = c.id
        LEFT JOIN interviews i ON i.candidate_id = c.id
    """
    params = []
    conditions = []

    if session_id:
        conditions.append("r.session_id = ?")
        params.append(session_id)
    if status_filter:
        conditions.append("r.status = ?")
        params.append(status_filter)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY r.rank ASC"

    rows = conn.execute(query, params).fetchall()
    conn.close()

    candidates = []
    for row in rows:
        c = dict(row)
        # Deserialise JSON fields
        c["skills"] = json.loads(c.get("skills") or "[]")
        c["education"] = json.loads(c.get("education") or "{}")
        c["matched_keywords"] = json.loads(c.get("matched_keywords") or "[]")
        # Apply search filter
        if search and search not in c["name"].lower() and search not in " ".join(c["skills"]).lower():
            continue
        candidates.append(c)

    return jsonify(candidates)


@candidates_bp.route("/candidates/export", methods=["GET"])
def export_csv():
    """GET /api/candidates/export?session_id=<id>  — returns CSV string"""
    import csv, io
    session_id = request.args.get("session_id", "")
    db_path = current_app.config["DATABASE"]
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT c.name, c.email, c.phone, c.experience, c.cgpa,
               r.lcs_score, r.knapsack_value, r.rank, r.status,
               i.date as interview_date, i.start_time, i.end_time, i.interviewer
        FROM candidates c
        LEFT JOIN results r ON r.candidate_id = c.id
        LEFT JOIN interviews i ON i.candidate_id = c.id
        WHERE r.session_id = ?
        ORDER BY r.rank
    """, (session_id,)).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Rank", "Name", "Email", "Phone", "Experience(yrs)", "CGPA",
        "LCS Score(%)", "Composite Score", "Status",
        "Interview Date", "Time", "Interviewer",
    ])
    for r in rows:
        writer.writerow([
            r["rank"], r["name"], r["email"], r["phone"],
            r["experience"], r["cgpa"], r["lcs_score"],
            round(r["knapsack_value"], 2), r["status"],
            r["interview_date"],
            f"{r['start_time']}–{r['end_time']}" if r["start_time"] else "",
            r["interviewer"] or "",
        ])

    from flask import Response
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=candidates_session_{session_id}.csv"},
    )
