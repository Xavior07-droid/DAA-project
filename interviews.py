"""Interviews route"""
import sqlite3
from flask import Blueprint, jsonify, request, current_app

interviews_bp = Blueprint("interviews", __name__)

@interviews_bp.route("/interviews", methods=["GET"])
def list_interviews():
    session_id = request.args.get("session_id")
    db_path = current_app.config["DATABASE"]
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    query = """
        SELECT i.*, c.name, c.email, r.rank, r.lcs_score
        FROM interviews i
        JOIN candidates c ON c.id = i.candidate_id
        LEFT JOIN results r ON r.id = i.result_id
    """
    params = []
    if session_id:
        query += " WHERE i.session_id = ?"
        params.append(session_id)
    query += " ORDER BY i.date, i.start_time"

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])
