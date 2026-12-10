"""
Flask Backend for the AI-Based FAQ Chatbot.

Exposes the web UI and REST API endpoints for natural-language FAQ matching
(NLTK preprocessing + TF-IDF + cosine similarity) and FAQ CRUD management.
"""

from __future__ import annotations

import os
import threading

from flask import Flask, jsonify, render_template, request

from chatbot.faq_manager import FAQManager
from chatbot.preprocessing import TextPreprocessor
from chatbot.similarity import FAQMatcher

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "faqs.json")
SIMILARITY_THRESHOLD = float(os.environ.get("FAQ_SIMILARITY_THRESHOLD", "0.30"))

app = Flask(__name__)

faq_manager = FAQManager(DATA_PATH)
preprocessor = TextPreprocessor(method="lemmatize", auto_download=True)
matcher = FAQMatcher(
    faqs=faq_manager.get_all_faqs(),
    threshold=SIMILARITY_THRESHOLD,
    preprocessor=preprocessor,
)
_matcher_lock = threading.RLock()


def _refresh_matcher() -> None:
    """Reload FAQs from storage and rebuild the TF-IDF similarity matrix."""
    with _matcher_lock:
        matcher.rebuild_index(faq_manager.get_all_faqs())


@app.route("/")
def index():
    """Render the main chatbot web interface."""
    return render_template("index.html")


@app.route("/api/health", methods=["GET"])
def health_check():
    """Return service status and loaded FAQ count."""
    faqs = faq_manager.get_all_faqs()
    return jsonify(
        {
            "status": "ok",
            "faq_count": len(faqs),
            "threshold": matcher.threshold,
        }
    )


@app.route("/api/chat", methods=["POST"])
def chat():
    """Process a user question and return the best matching FAQ answer."""
    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or "").strip()

    if not question:
        return jsonify({"error": "Please enter a question."}), 400

    threshold = payload.get("threshold")
    if threshold is not None:
        try:
            threshold = max(0.0, min(1.0, float(threshold)))
        except (TypeError, ValueError):
            return jsonify({"error": "Threshold must be a number between 0 and 1."}), 400

    with _matcher_lock:
        result = matcher.find_best_match(question, threshold=threshold)

    return jsonify(result.to_dict())


@app.route("/api/faqs", methods=["GET"])
def list_faqs():
    """List all FAQs with optional category or search query filtering."""
    category = (request.args.get("category") or "").strip()
    search = (request.args.get("q") or "").strip().lower()

    faqs = faq_manager.get_all_faqs()
    categories = faq_manager.get_categories()

    if category and category.lower() != "all":
        faqs = [
            faq
            for faq in faqs
            if faq.get("category", "").lower() == category.lower()
        ]

    if search:
        faqs = [
            faq
            for faq in faqs
            if search in faq.get("question", "").lower()
            or search in faq.get("answer", "").lower()
            or search in faq.get("category", "").lower()
        ]

    return jsonify(
        {
            "faqs": faqs,
            "categories": categories,
            "total": len(faqs),
        }
    )


@app.route("/api/faqs", methods=["POST"])
def create_faq():
    """Create a new FAQ entry and update the TF-IDF index."""
    payload = request.get_json(silent=True) or {}
    question = (payload.get("question") or "").strip()
    answer = (payload.get("answer") or "").strip()
    category = (payload.get("category") or "General").strip()

    if not question or not answer:
        return (
            jsonify({"error": "Both 'question' and 'answer' fields are required."}),
            400,
        )

    try:
        created = faq_manager.add_faq(
            question=question, answer=answer, category=category
        )
        _refresh_matcher()
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({"message": "FAQ added successfully.", "faq": created}), 201


@app.route("/api/faqs/<int:faq_id>", methods=["PUT"])
def update_faq(faq_id: int):
    """Update an existing FAQ entry and rebuild the TF-IDF index."""
    payload = request.get_json(silent=True) or {}
    question = payload.get("question")
    answer = payload.get("answer")
    category = payload.get("category")

    if question is None and answer is None and category is None:
        return (
            jsonify({"error": "Provide at least one field to update."}),
            400,
        )

    try:
        updated = faq_manager.update_faq(
            faq_id=faq_id,
            question=question,
            answer=answer,
            category=category,
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if updated is None:
        return jsonify({"error": f"FAQ with ID {faq_id} not found."}), 404

    _refresh_matcher()
    return jsonify({"message": "FAQ updated successfully.", "faq": updated})


@app.route("/api/faqs/<int:faq_id>", methods=["DELETE"])
def delete_faq(faq_id: int):
    """Delete an FAQ entry and rebuild the TF-IDF index."""
    deleted = faq_manager.delete_faq(faq_id)
    if not deleted:
        return jsonify({"error": f"FAQ with ID {faq_id} not found."}), 404

    _refresh_matcher()
    return jsonify({"message": "FAQ deleted successfully.", "id": faq_id})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)

