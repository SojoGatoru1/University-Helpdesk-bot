"""Answer engine for the University Helpdesk Bot.

Pure Python, no third-party packages and no tkinter, so it can be tested
and reused without a display. It reads the knowledge base from a CSV file
and picks the closest question using TF-IDF cosine similarity.
"""

import csv
import math
import re
from collections import Counter
from pathlib import Path

DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "helpdesk_data.csv"
MIN_SCORE = 0.20  # below this the bot answers "I don't know"

STOPWORDS = {
    "a", "an", "the", "is", "are", "am", "was", "were", "be", "to", "of", "in",
    "on", "for", "and", "or", "my", "me", "i", "you", "your", "it", "do", "does",
    "can", "could", "what", "whats", "which", "who", "how", "please", "tell",
    "about", "at", "by", "with", "this", "that", "there", "any", "will", "would",
    "should", "we", "our", "us", "s", "know", "want", "need", "get", "hi", "hello",
}

UNKNOWN_REPLY = "Sorry, I can't answer that question at this moment."

# Everyday words that don't change the topic. Any OTHER word in a question must
# appear in the matched CSV row, otherwise the bot says it can't answer.
FILLER_WORDS = {
    "when", "much", "many", "does", "did", "has", "have", "had", "if", "from",
    "so", "also", "just", "some", "more", "info", "information", "detail",
    "details", "give", "show", "pls", "plz", "hey", "thanks", "thank",
    "come", "out", "number",
}

# Different words that mean the same thing -> one common word
SYNONYMS = {
    "gpa": "cgpa", "deadline": "due", "last": "due", "timing": "time",
    "hours": "time", "hour": "time", "open": "time", "opening": "time",
    "close": "time", "closing": "time", "fees": "fee", "payment": "pay",
    "paying": "pay", "installment": "pay", "monthly": "month",
    "requirements": "requirement", "eligibility": "requirement",
    "eligible": "requirement", "qualify": "requirement", "fine": "late",
    "penalty": "late", "exam": "exam", "exams": "exam", "test": "exam",
    "enroll": "register", "registration": "register", "assignments": "assignment",
    "homework": "assignment", "submission": "submit",
}


GREETING_REPLY = "Hello! How may I help you?"
GREETING_PATTERN = re.compile(
    r"(hi+|hello+|hey+|good (morning|afternoon|evening))( there)?")


def is_greeting(text):
    """True only if the whole message is a greeting, e.g. 'Hello!'."""
    words = " ".join(re.findall(r"[a-z]+", text.lower()))
    return GREETING_PATTERN.fullmatch(words) is not None


def stem(word):
    """Very small stemmer: strips common English endings."""
    for suffix in ("ation", "ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def clean(text):
    words = re.findall(r"[a-z0-9+./]+", text.lower())
    out = []
    for w in words:
        w = w.strip("./")
        if not w or w in STOPWORDS:
            continue
        w = SYNONYMS.get(w, w)
        out.append(stem(w))
    return out


class HelpdeskBot:
    def __init__(self, csv_path):
        self.rows = []
        with open(csv_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.rows.append(row)
        if not self.rows:
            raise ValueError("The CSV file is empty.")

        # Each document = question + keywords (+ category)
        docs = [
            clean(r["question"] + " " + r.get("keywords", "") + " " + r.get("category", ""))
            for r in self.rows
        ]
        n = len(docs)
        df = Counter(word for d in docs for word in set(d))
        self.idf = {w: math.log((n + 1) / (c + 1)) + 1 for w, c in df.items()}
        self.vectors = [self._vector(d) for d in docs]
        # All words each row talks about, including its answer text
        self.row_words = [
            set(d) | set(clean(r["answer"])) for d, r in zip(docs, self.rows)
        ]

    def _vector(self, words):
        tf = Counter(words)
        vec = {w: c * self.idf.get(w, 0.0) for w, c in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {w: v / norm for w, v in vec.items()}

    def answer(self, question):
        if is_greeting(question):
            return GREETING_REPLY, 1.0, None
        words = clean(question)
        if not words:
            return "Please type a question.", 0.0, None
        q_vec = self._vector(words)
        filler = set(clean(" ".join(FILLER_WORDS)))
        topic_words = set(words) - filler
        best_i, best_score = None, 0.0
        for i, d_vec in enumerate(self.vectors):
            score = sum(v * d_vec.get(w, 0.0) for w, v in q_vec.items())
            if score > best_score and topic_words <= self.row_words[i]:
                best_i, best_score = i, score
        if best_i is None or best_score < MIN_SCORE:
            return UNKNOWN_REPLY, best_score, None
        row = self.rows[best_i]
        return row["answer"], best_score, row
