"""JSON error responses: every error matches the API contract shape."""
from flask import jsonify
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException


class APIError(Exception):
    """An error from the API contract, returned as JSON."""
    def __init__(self, error, message, status_code=400):
        super().__init__(message)
        self.error = error
        self.message = message
        self.status_code = status_code


def register_error_handlers(app):
    """Turn every error into {"error": "...", "message": "..."}."""

    @app.errorhandler(APIError)
    def handle_api_error(e):
        return jsonify(error=e.error, message=e.message), e.status_code

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        return jsonify(error="csrf_failed", message=e.description), 400

    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        response = e.get_response()
        response.data = jsonify(
            error=e.name.lower().replace(" ", "_"),
            message=e.description,
        ).get_data()
        response.content_type = "application/json"
        return response
