#!/usr/bin/env python3
"""AI Query Service: POST /api/ask for the client web page."""
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request

from agent import ask_agent

load_dotenv()

DEBUG_TOOLS = os.getenv("DEBUG_TOOLS", "false").lower() == "true"
MAX_QUESTION_LENGTH = 500
NO_ANSWER = ("Sorry, I could not answer that. I can help with product "
             "details, product availability, branch stock and shopping lists.")

app = Flask(__name__)


@app.post("/api/ask")
async def ask():
    """Receive {"question"} and return {"answer"} (and tools_used in debug)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    question = data.get("question")

    if not isinstance(question, str) or not question.strip():
        return jsonify(error="invalid_question",
                       message="The question is required."), 400
    if len(question) > MAX_QUESTION_LENGTH:
        return jsonify(error="invalid_question",
                       message="The question is too long (max 500)."), 400

    try:
        answer, tools_used = await ask_agent(question.strip())
    except Exception:
        # Model or MCP server not reachable: log the details, hide them
        app.logger.exception("The agent failed to answer")
        return jsonify(error="ai_unavailable",
                       message="The assistant is not available now."), 503

    body = {"answer": answer or NO_ANSWER}
    if DEBUG_TOOLS:
        body["tools_used"] = tools_used
    return jsonify(body)
