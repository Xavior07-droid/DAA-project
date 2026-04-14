"""Analysis sessions route"""
import sqlite3
from flask import Blueprint, jsonify, current_app

analysis_bp = Blueprint("analysis", __name__)

@analysis_bp.route("/sessions", methods=["GET"])
def list_sessions():
    db_path = current_app.config["DATABASE"]
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM analysis_sessions ORDER BY created_at DESC LIMIT 20"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@analysis_bp.route("/sessions/<int:session_id>", methods=["GET"])
def get_session(session_id):
    db_path = current_app.config["DATABASE"]
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        "SELECT * FROM analysis_sessions WHERE id=?", (session_id,)
    ).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Session not found"}), 404
    return jsonify(dict(row))
