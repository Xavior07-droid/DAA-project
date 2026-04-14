"""
Upload Route — /api/upload
Accepts multiple resume files + job description.
Parses resumes, saves candidates to DB, triggers pipeline.
"""

import json
import os
from flask import Blueprint, request, jsonify, current_app
import sqlite3
from services.resume_parser import parse_resume
from services.pipeline import run_analysis_pipeline

upload_bp = Blueprint("upload", __name__)


@upload_bp.route("/api/upload", methods=["POST"])
def upload_resumes():
    """
    POST /api/upload
    Form fields:
        files[]        : one or more resume files (PDF or TXT)
        job_description: plain text job description
        job_title      : (optional) role title
        top_n          : (optional) how many to select, default 5
    """
    files = request.files.getlist("files[]")
    job_description = request.form.get("job_description", "").strip()
    job_title = request.form.get("job_title", "Open Position").strip()
    top_n = int(request.form.get("top_n", 5))

    if not files:
        return jsonify({"error": "No resume files provided"}), 400
    if not job_description:
        return jsonify({"error": "Job description is required"}), 400

    db_path = current_app.config["DATABASE"]
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # ── Create analysis session ───────────────────────────────────────────────
    cur.execute(
        "INSERT INTO analysis_sessions (job_description, job_title, status) VALUES (?,?,?)",
        (job_description, job_title, "pending"),
    )
    session_id = cur.lastrowid
    conn.commit()

    # ── Parse and store each resume ───────────────────────────────────────────
    candidate_ids = []
    parse_errors = []

    for f in files:
        if not f or not f.filename:
            continue
        try:
            file_bytes = f.read()
            parsed = parse_resume(file_bytes, f.filename)

            cur.execute(
                """
                INSERT INTO candidates
                    (name, email, phone, resume_text, skills,
                     education, experience, cgpa, file_name)
                VALUES (?,?,?,?,?,?,?,?,?)
                """,
                (
                    parsed["name"],
                    parsed["email"],
                    parsed["phone"],
                    parsed["raw_text"],
                    json.dumps(parsed["skills"]),
                    json.dumps(parsed["education"]),
                    parsed["experience"],
                    parsed["cgpa"],
                    f.filename,
                ),
            )
            candidate_ids.append(cur.lastrowid)
        except Exception as e:
            parse_errors.append({"file": f.filename, "error": str(e)})

    conn.commit()
    conn.close()

    if not candidate_ids:
        return jsonify({
            "error": "Could not parse any resumes",
            "details": parse_errors,
        }), 422

    # ── Run the full pipeline ─────────────────────────────────────────────────
    try:
        result = run_analysis_pipeline(
            session_id=session_id,
            job_description=job_description,
            candidate_ids=candidate_ids,
            db_path=db_path,
            top_n=top_n,
        )
        return jsonify({
            "session_id"   : session_id,
            "total_parsed" : len(candidate_ids),
            "parse_errors" : parse_errors,
            "ranked"       : result["ranked"],
            "schedule"     : result["schedule"],
        }), 200

    except Exception as e:
        return jsonify({"error": f"Pipeline failed: {str(e)}"}), 500
