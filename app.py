"""
AI-Powered Resume Screening & Hiring System
Main Flask Application Entry Point
"""

from flask import Flask
from flask_cors import CORS
from database.db import init_db
from routes.upload import upload_bp
from routes.analysis import analysis_bp
from routes.candidates import candidates_bp
from routes.interviews import interviews_bp

def create_app():
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Configuration
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload
    app.config['UPLOAD_FOLDER'] = 'uploads'
    app.config['DATABASE'] = 'database/hiring.db'

    # Initialize database
    init_db(app)

    # Register blueprints
    app.register_blueprint(upload_bp,     url_prefix='/api')
    app.register_blueprint(analysis_bp,   url_prefix='/api')
    app.register_blueprint(candidates_bp, url_prefix='/api')
    app.register_blueprint(interviews_bp, url_prefix='/api')

    @app.route('/api/health')
    def health():
        return {'status': 'ok', 'message': 'Resume Screening API is running'}

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
