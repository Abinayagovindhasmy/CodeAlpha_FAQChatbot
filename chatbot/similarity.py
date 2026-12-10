"""
TF-IDF Vectorization and Cosine Similarity Matching Module.

Matches user queries against stored FAQ questions using Scikit-learn's
TfidfVectorizer and cosine_similarity.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from chatbot.preprocessing import TextPreprocessor

FALLBACK_ANSWER = (
    "Sorry, I couldn't find a suitable answer. Please try asking differently."
)


@dataclass
class MatchResult:
    """Structured result from matching a user query against the FAQ corpus."""

    matched: bool
    answer: str
    score: float
    matched_question: str | None
    matched_id: int | None
    category: str | None
    suggestions: List[Dict[str, Any]]
    processed_query: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "matched": self.matched,
            "answer": self.answer,
            "score": round(float(self.score), 4),
            "similarity_percent": round(float(self.score) * 100, 1),
            "matched_question": self.matched_question,
            "matched_id": self.matched_id,
            "category": self.category,
            "suggestions": self.suggestions,
            "processed_query": self.processed_query,
        }


class FAQMatcher:
    """Computes TF-IDF vectors and finds the closest FAQ via cosine similarity."""

    def __init__(
        self,
        faqs: List[Dict[str, Any]],
        threshold: float = 0.30,
        preprocessor: TextPreprocessor | None = None,
    ) -> None:
        self.threshold = threshold
        self.preprocessor = preprocessor or TextPreprocessor(method="lemmatize")
        self.faqs: List[Dict[str, Any]] = []
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        self._faq_matrix = None
        self.rebuild_index(faqs)

    def rebuild_index(self, faqs: List[Dict[str, Any]]) -> None:
        """Preprocess all FAQ questions and rebuild the TF-IDF matrix."""
        self.faqs = list(faqs)
        if not self.faqs:
            self._faq_matrix = None
            return

        processed_questions = [
            self.preprocessor.preprocess(faq.get("question", ""))
            for faq in self.faqs
        ]

        # Guard against an entirely empty vocabulary when all entries lack tokens
        if not any(processed_questions):
            self._faq_matrix = None
            return

        self._faq_matrix = self.vectorizer.fit_transform(processed_questions)

    def find_best_match(
        self,
        user_query: str,
        threshold: float | None = None,
        top_suggestions: int = 3,
    ) -> MatchResult:
        """
        Find the best matching FAQ for a user query.

        Args:
            user_query: Raw question text from the user.
            threshold: Optional override for minimum cosine similarity (default 0.30).
            top_suggestions: Number of related questions to include when below threshold.

        Returns:
            MatchResult containing the answer, similarity score, and optional suggestions.
        """
        active_threshold = self.threshold if threshold is None else threshold
        processed_query = self.preprocessor.preprocess(user_query)

        if not processed_query or self._faq_matrix is None or not self.faqs:
            return MatchResult(
                matched=False,
                answer=FALLBACK_ANSWER,
                score=0.0,
                matched_question=None,
                matched_id=None,
                category=None,
                suggestions=self._default_suggestions(top_suggestions),
                processed_query=processed_query,
            )

        query_vector = self.vectorizer.transform([processed_query])
        similarities = cosine_similarity(query_vector, self._faq_matrix).flatten()

        best_idx = int(np.argmax(similarities))
        best_score = float(similarities[best_idx])

        if best_score >= active_threshold:
            best_faq = self.faqs[best_idx]
            return MatchResult(
                matched=True,
                answer=best_faq["answer"],
                score=best_score,
                matched_question=best_faq["question"],
                matched_id=best_faq.get("id"),
                category=best_faq.get("category"),
                suggestions=[],
                processed_query=processed_query,
            )

        # Provide relevant partial matches as clickable suggestions when below threshold
        ranked_indices = np.argsort(similarities)[::-1]
        suggestions: List[Dict[str, Any]] = []
        for idx in ranked_indices:
            score = float(similarities[idx])
            if score < 0.08:
                break
            faq = self.faqs[int(idx)]
            suggestions.append(
                {
                    "id": faq.get("id"),
                    "question": faq["question"],
                    "category": faq.get("category", "General"),
                    "similarity_percent": round(score * 100, 1),
                }
            )
            if len(suggestions) >= top_suggestions:
                break

        if not suggestions:
            suggestions = self._default_suggestions(top_suggestions)

        return MatchResult(
            matched=False,
            answer=FALLBACK_ANSWER,
            score=best_score,
            matched_question=None,
            matched_id=None,
            category=None,
            suggestions=suggestions,
            processed_query=processed_query,
        )

    def _default_suggestions(self, limit: int) -> List[Dict[str, Any]]:
        return [
            {
                "id": faq.get("id"),
                "question": faq["question"],
                "category": faq.get("category", "General"),
                "similarity_percent": 0.0,
            }
            for faq in self.faqs[:limit]
        ]

