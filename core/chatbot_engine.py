"""Engine chatbot berbasis kemiripan TF-IDF."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class ChatbotEngine:
    """Mencocokkan pesan pengguna dengan pattern intent menggunakan TF-IDF."""

    def __init__(self, dm: Any) -> None:
        self.dm = dm
        theme_path = Path(__file__).resolve().parents[1] / "themes" / "flight.json"
        with theme_path.open(encoding="utf-8") as theme_file:
            theme = json.load(theme_file)

        self.intents = theme["intents"]
        self.patterns: List[str] = []
        self.pattern_intents: List[Dict[str, Any]] = []
        for intent in self.intents:
            for pattern in intent["patterns"]:
                self.patterns.append(self._preprocess(pattern))
                self.pattern_intents.append(intent)

        self.vectorizer = TfidfVectorizer()
        self.pattern_vectors = self.vectorizer.fit_transform(self.patterns)
        self.fallback = next(intent for intent in self.intents if intent["tag"] == "fallback")

    @staticmethod
    def _preprocess(text: str) -> str:
        """Mengubah teks menjadi lowercase dan menghapus tanda baca."""
        return re.sub(r"[^\w\s]", "", text.lower())

    def _fallback_reply(self) -> str:
        return self.fallback["responses"][0]

    def _fill_placeholders(self, reply: str) -> str:
        if "{ringkasan_hemat}" not in reply:
            return reply

        stats = self.dm.get_global_stats()
        saving = stats.get("rata_rata_penghematan_persen", 0)
        summary = (
            f"Data penerbangan yang dianalisis menunjukkan potensi penghematan "
            f"rata-rata sekitar {saving:.2f} persen."
        )
        return reply.replace("{ringkasan_hemat}", summary)

    def respond(self, message: str) -> Dict[str, Any]:
        """Menghasilkan respons intent dengan skor kemiripan tertinggi."""
        query = self._preprocess(message or "")
        if not query:
            return {
                "reply": self._fallback_reply(),
                "method_used": "tfidf_similarity",
                "score": 0.0,
            }

        query_vector = self.vectorizer.transform([query])
        similarities = cosine_similarity(query_vector, self.pattern_vectors)[0]
        best_index = int(similarities.argmax())
        best_similarity = float(similarities[best_index])
        score = round(best_similarity, 2)
        intent = self.pattern_intents[best_index]
        if best_similarity < 0.3:
            intent = self.fallback

        reply = self._fill_placeholders(intent["responses"][0])
        return {
            "reply": reply,
            "method_used": "tfidf_similarity",
            "score": score,
        }
