"""
NLP Text Preprocessing Module.

Provides tokenization, lowercasing, punctuation/noise removal, stop-word
removal, and lemmatization/stemming using NLTK (with safe offline fallbacks).
"""

from __future__ import annotations

import os
import re
from typing import Iterable, List

import nltk
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer, WordNetLemmatizer
from nltk.tokenize import word_tokenize

# Store downloaded NLTK data inside the project directory if not already present
_PROJECT_NLTK_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "nltk_data"
)
if os.path.isdir(_PROJECT_NLTK_DIR) and _PROJECT_NLTK_DIR not in nltk.data.path:
    nltk.data.path.insert(0, _PROJECT_NLTK_DIR)

# Compact fallback stop-word set used only if NLTK's stopwords corpus is unavailable
_FALLBACK_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
        "can", "could", "did", "do", "does", "doing", "for", "from", "had",
        "has", "have", "having", "he", "her", "here", "hers", "herself", "him",
        "himself", "his", "how", "i", "if", "in", "into", "is", "it", "its",
        "itself", "just", "me", "more", "most", "my", "myself", "no", "nor",
        "not", "now", "of", "off", "on", "once", "only", "or", "other", "our",
        "ours", "ourselves", "out", "over", "own", "s", "same", "she", "should",
        "so", "some", "such", "t", "than", "that", "the", "their", "theirs",
        "them", "themselves", "then", "there", "these", "they", "this", "those",
        "through", "to", "too", "under", "until", "up", "very", "was", "we",
        "were", "what", "when", "where", "which", "while", "who", "whom", "why",
        "will", "with", "you", "your", "yours", "yourself", "yourselves",
    }
)

_NLTK_RESOURCES = [
    ("tokenizers/punkt", "punkt"),
    ("tokenizers/punkt_tab", "punkt_tab"),
    ("corpora/stopwords", "stopwords"),
    ("corpora/wordnet", "wordnet"),
    ("corpora/omw-1.4", "omw-1.4"),
]


def ensure_nltk_resources(download_missing: bool = True) -> None:
    """Ensure required NLTK corpora and tokenizers are available."""
    for resource_path, package_name in _NLTK_RESOURCES:
        found = False
        for candidate in (resource_path, f"{resource_path}.zip"):
            try:
                nltk.data.find(candidate)
                found = True
                break
            except LookupError:
                continue

        if found or not download_missing:
            continue

        try:
            os.makedirs(_PROJECT_NLTK_DIR, exist_ok=True)
            if _PROJECT_NLTK_DIR not in nltk.data.path:
                nltk.data.path.insert(0, _PROJECT_NLTK_DIR)
            nltk.download(package_name, download_dir=_PROJECT_NLTK_DIR, quiet=True)
        except Exception:
            # Offline or restricted environment: fallback handlers remain active
            pass


class TextPreprocessor:
    """
    Cleans and normalizes natural language text for TF-IDF matching.

    Pipeline:
        1. Lowercase and normalize common academic terms (e.g., B.Tech -> btech).
        2. Remove punctuation and non-alphanumeric noise.
        3. Tokenize into individual words.
        4. Filter out English stop words.
        5. Apply lemmatization (default) or Porter stemming.
    """

    def __init__(
        self,
        method: str = "lemmatize",
        extra_stopwords: Iterable[str] | None = None,
        auto_download: bool = True,
    ) -> None:
        if method not in {"lemmatize", "stem"}:
            raise ValueError("method must be either 'lemmatize' or 'stem'")

        self.method = method
        ensure_nltk_resources(download_missing=auto_download)

        self._lemmatizer = WordNetLemmatizer()
        self._stemmer = PorterStemmer()
        self._stop_words = self._load_stopwords(extra_stopwords)

    @staticmethod
    def _load_stopwords(extra_stopwords: Iterable[str] | None) -> set[str]:
        try:
            words = set(stopwords.words("english"))
        except LookupError:
            words = set(_FALLBACK_STOPWORDS)

        if extra_stopwords:
            words.update(w.lower().strip() for w in extra_stopwords)
        return words

    @staticmethod
    def _normalize_text(text: str) -> str:
        """Lowercase, normalize dotted acronyms/hyphenations, and strip punctuation."""
        cleaned = text.lower().strip()
        # Normalize common campus acronyms/terms before punctuation removal
        cleaned = re.sub(r"\bb\.?\s*tech\b", "btech", cleaned)
        cleaned = re.sub(r"\bm\.?\s*tech\b", "mtech", cleaned)
        cleaned = re.sub(r"\bb\.?\s*sc\b", "bsc", cleaned)
        cleaned = re.sub(r"\bm\.?\s*sc\b", "msc", cleaned)
        cleaned = re.sub(r"\bb\.?\s*com\b", "bcom", cleaned)
        cleaned = re.sub(r"\bwi[\s-]?fi\b", "wifi", cleaned)
        cleaned = re.sub(r"\be[\s-]?mail\b", "email", cleaned)
        # Replace punctuation and special characters with spaces
        cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def _tokenize(self, text: str) -> List[str]:
        try:
            return word_tokenize(text)
        except LookupError:
            return re.findall(r"[a-z0-9]+", text)

    def _normalize_token(self, token: str) -> str:
        if self.method == "stem":
            return self._stemmer.stem(token)

        try:
            # Lemmatize verb forms first (e.g., applying -> apply), then noun forms
            lemma = self._lemmatizer.lemmatize(token, pos="v")
            return self._lemmatizer.lemmatize(lemma, pos="n")
        except LookupError:
            return self._stemmer.stem(token)

    def preprocess_tokens(self, text: str) -> List[str]:
        """Return cleaned, stop-word-filtered, lemmatized/stemmed tokens."""
        if not text or not isinstance(text, str):
            return []

        normalized = self._normalize_text(text)
        if not normalized:
            return []

        tokens = self._tokenize(normalized)
        processed: List[str] = []
        for token in tokens:
            if len(token) <= 1 and not token.isdigit():
                continue
            if token in self._stop_words:
                continue
            lemma = self._normalize_token(token)
            if lemma and lemma not in self._stop_words:
                processed.append(lemma)
        return processed

    def preprocess(self, text: str) -> str:
        """Return preprocessed text joined as a single space-separated string."""
        return " ".join(self.preprocess_tokens(text))


_default_preprocessor: TextPreprocessor | None = None


def preprocess_text(text: str, method: str = "lemmatize") -> str:
    """Convenience function to preprocess a string using a shared preprocessor."""
    global _default_preprocessor
    if _default_preprocessor is None or _default_preprocessor.method != method:
        _default_preprocessor = TextPreprocessor(method=method)
    return _default_preprocessor.preprocess(text)

