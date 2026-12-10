# AI-Based University FAQ Chatbot (NLP + TF-IDF + Cosine Similarity)

An intelligent, beginner-friendly **FAQ Chatbot** web application built with **Python, Flask, NLTK, Scikit-learn, HTML, CSS, and JavaScript**. Users can ask university-related questions in natural language, and the chatbot matches them against a curated 55-question knowledge base using NLP text preprocessing, TF-IDF vectorization, and cosine similarity.

---

## Features

- **55+ University FAQs** stored in `data/faqs.json` covering Admissions, Courses, Fees, Examinations, Attendance, Placements, Scholarships, Hostel Facilities, Campus Facilities, Contact Information, and General Portal help.
- **NLP Preprocessing Pipeline (`chatbot/preprocessing.py`)** using NLTK:
  - Lowercasing & academic abbreviation normalization (e.g., `B.Tech` -> `btech`, `Wi-Fi` -> `wifi`)
  - Punctuation & special character removal
  - Word tokenization (`nltk.word_tokenize`)
  - English stop-word removal (`nltk.corpus.stopwords`)
  - Lemmatization (`WordNetLemmatizer`) or stemming (`PorterStemmer`)
- **TF-IDF & Cosine Similarity Engine (`chatbot/similarity.py`)**:
  - Uses Scikit-learn's `TfidfVectorizer` (unigrams + bigrams) and `cosine_similarity`
  - Configurable minimum similarity threshold (default `0.30`)
  - Friendly fallback message when no FAQ meets the threshold, accompanied by top clickable suggestions
- **Modern Responsive UI (`templates/index.html`, `static/style.css`, `static/script.js`)**:
  - Right-aligned user messages, left-aligned bot replies
  - Displays matched FAQ question, category badge, and similarity percentage
  - Suggested/example questions, typing indicator, clear chat, and mobile-friendly layout
  - **Built-in FAQ Manager** modal/drawer to search, filter, add, edit, and delete FAQs in real time

---

## Project Structure

```text
faq_chatbot/
│
├── app.py                  # Flask server & REST API endpoints
├── requirements.txt        # Python dependencies
├── README.md               # Documentation
│
├── data/
│   └── faqs.json           # 55+ University FAQs dataset
│
├── chatbot/
│   ├── __init__.py
│   ├── preprocessing.py    # NLTK text cleaning, stop-word removal, lemmatization
│   ├── similarity.py       # TF-IDF vectorization & cosine similarity matching
│   └── faq_manager.py      # Thread-safe JSON CRUD manager
│
├── templates/
│   └── index.html          # Main chatbot & FAQ manager interface
│
└── static/
    ├── style.css           # Responsive styling
    └── script.js           # Frontend chat & FAQ CRUD logic
```

---

## Quick Start

1. **Navigate to the project directory:**
   ```bash
   cd faq_chatbot
   ```

2. **Create and activate a virtual environment (recommended):**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Flask application:**
   ```bash
   python app.py
   ```
   *(On the first run, NLTK automatically downloads `punkt`, `punkt_tab`, `stopwords`, `wordnet`, and `omw-1.4` into a local `nltk_data/` folder if needed.)*

5. **Open in your browser:**
   Visit [http://127.0.0.1:5000](http://127.0.0.1:5000).

---

## REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the chatbot web interface |
| `GET` | `/api/health` | Returns server status, FAQ count, and similarity threshold |
| `POST` | `/api/chat` | Accepts `{"question": "..."}` and returns the matched answer, score, and suggestions |
| `GET` | `/api/faqs` | Lists all FAQs (supports `?category=` and `?q=` filters) |
| `POST` | `/api/faqs` | Adds a new FAQ and rebuilds the TF-IDF index |
| `PUT` | `/api/faqs/<id>` | Updates an existing FAQ and rebuilds the TF-IDF index |
| `DELETE` | `/api/faqs/<id>` | Deletes an FAQ and rebuilds the TF-IDF index |

