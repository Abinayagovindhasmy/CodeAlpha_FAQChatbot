"""
FAQ Chatbot NLP Package.

Exports the core components for text preprocessing, TF-IDF cosine similarity
matching, and JSON-backed FAQ dataset management.
"""

from chatbot.faq_manager import FAQManager
from chatbot.preprocessing import TextPreprocessor, preprocess_text
from chatbot.similarity import FAQMatcher

__all__ = [
    "FAQManager",
    "FAQMatcher",
    "TextPreprocessor",
    "preprocess_text",
]

