"""
FAQ Dataset Management Module.

Provides thread-safe CRUD operations for storing, retrieving, adding,
updating, and deleting FAQs persisted in a JSON file.
"""

from __future__ import annotations

import json
import os
import threading
from typing import Any, Dict, List


class FAQManager:
    """Manages FAQ entries backed by a JSON dataset file."""

    def __init__(self, data_path: str) -> None:
        self.data_path = data_path
        self._lock = threading.RLock()
        self._ensure_data_file()

    def _ensure_data_file(self) -> None:
        os.makedirs(os.path.dirname(self.data_path), exist_ok=True)
        if not os.path.exists(self.data_path):
            with open(self.data_path, "w", encoding="utf-8") as f:
                json.dump([], f, indent=2)

    def _read_all(self) -> List[Dict[str, Any]]:
        with open(self.data_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("FAQ dataset JSON must contain a list of FAQ objects.")
        return data

    def _write_all(self, faqs: List[Dict[str, Any]]) -> None:
        temp_path = f"{self.data_path}.tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(faqs, f, indent=2, ensure_ascii=False)
        os.replace(temp_path, self.data_path)

    def get_all_faqs(self) -> List[Dict[str, Any]]:
        """Return all stored FAQs."""
        with self._lock:
            return self._read_all()

    def get_faq_by_id(self, faq_id: int) -> Dict[str, Any] | None:
        """Return a single FAQ by its numeric ID, or None if not found."""
        with self._lock:
            for faq in self._read_all():
                if faq.get("id") == faq_id:
                    return faq
        return None

    def add_faq(
        self, question: str, answer: str, category: str = "General"
    ) -> Dict[str, Any]:
        """Add a new FAQ entry and persist it to JSON."""
        clean_q = question.strip()
        clean_a = answer.strip()
        clean_cat = (category or "General").strip() or "General"

        if not clean_q or not clean_a:
            raise ValueError("Both question and answer are required.")

        with self._lock:
            faqs = self._read_all()
            next_id = max((int(item.get("id", 0)) for item in faqs), default=0) + 1
            new_faq = {
                "id": next_id,
                "category": clean_cat,
                "question": clean_q,
                "answer": clean_a,
            }
            faqs.append(new_faq)
            self._write_all(faqs)
            return new_faq

    def update_faq(
        self,
        faq_id: int,
        question: str | None = None,
        answer: str | None = None,
        category: str | None = None,
    ) -> Dict[str, Any] | None:
        """Update an existing FAQ by ID. Returns the updated FAQ or None if missing."""
        with self._lock:
            faqs = self._read_all()
            for faq in faqs:
                if faq.get("id") == faq_id:
                    if question is not None:
                        clean_q = question.strip()
                        if not clean_q:
                            raise ValueError("Question cannot be empty.")
                        faq["question"] = clean_q
                    if answer is not None:
                        clean_a = answer.strip()
                        if not clean_a:
                            raise ValueError("Answer cannot be empty.")
                        faq["answer"] = clean_a
                    if category is not None:
                        clean_cat = category.strip() or "General"
                        faq["category"] = clean_cat
                    self._write_all(faqs)
                    return faq
        return None

    def delete_faq(self, faq_id: int) -> bool:
        """Delete an FAQ by ID. Returns True if an entry was removed."""
        with self._lock:
            faqs = self._read_all()
            updated = [faq for faq in faqs if faq.get("id") != faq_id]
            if len(updated) == len(faqs):
                return False
            self._write_all(updated)
            return True

    def get_categories(self) -> List[str]:
        """Return a sorted list of unique FAQ categories."""
        with self._lock:
            categories = {
                faq.get("category", "General")
                for faq in self._read_all()
                if faq.get("category")
            }
            return sorted(categories)

