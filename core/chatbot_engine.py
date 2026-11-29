"""Engine chatbot berbasis kemiripan TF-IDF."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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

    @staticmethod
    def _number(value: Any) -> str:
        """Format nominal tanpa angka desimal dan memakai pemisah ribuan Indonesia."""
        return f"{round(float(value)):,}".replace(",", ".")

    def _frame(self) -> Any:
        return getattr(self.dm, "df", getattr(self.dm, "data", None))

    def _entities(self, message: str) -> Dict[str, Any]:
        text = message.lower().replace("_", " ")
        cities = ["Delhi", "Mumbai", "Bangalore", "Kolkata", "Hyderabad", "Chennai"]
        city_group = "|".join(re.escape(city) for city in cities)
        origin: Optional[str] = None
        destination: Optional[str] = None

        route = re.search(
            rf"(?:\bdari\s+)?(?P<origin>{city_group})\s+ke\s+(?P<destination>{city_group})\b",
            text,
            re.IGNORECASE,
        )
        if route:
            origin = route.group("origin").title()
            destination = route.group("destination").title()
        else:
            destination_match = re.search(
                rf"\b(?:ke|tujuan)\s+(?P<city>{city_group})\b", text, re.IGNORECASE
            )
            origin_match = re.search(
                rf"\bdari\s+(?P<city>{city_group})\b", text, re.IGNORECASE
            )
            if destination_match:
                destination = destination_match.group("city").title()
            if origin_match:
                origin = origin_match.group("city").title()

            mentioned = [
                (match.start(), match.group(0).title())
                for match in re.finditer(rf"\b(?:{city_group})\b", text, re.IGNORECASE)
            ]
            if not origin and not destination and len(mentioned) == 1:
                if re.search(r"\b(?:ke|tujuan)\s*$", text[:mentioned[0][0]]):
                    destination = mentioned[0][1]
                else:
                    origin = mentioned[0][1]

        frame = self._frame()
        airline: Optional[str] = None
        if frame is not None:
            compact_text = re.sub(r"[\s_]", "", text)
            airline_values = sorted(
                (str(value) for value in frame["airline"].dropna().unique()),
                key=len,
                reverse=True,
            )
            for value in airline_values:
                compact_value = re.sub(r"[\s_]", "", value.lower())
                if compact_value in compact_text:
                    airline = value
                    break

        business = bool(re.search(r"\b(?:bisnis|business)\b", text))
        keywords = ["waktu aman", "kapan beli", "dadakan", "mepet", "termurah", "murah", "selisih"]
        return {
            "asal": origin,
            "tujuan": destination,
            "airline": airline,
            "kelas": "Business" if business else "Economy",
            "kelas_disebut": business,
            "keyword": any(keyword in text for keyword in keywords),
        }

    @staticmethod
    def _dataframe_reply(reply: str, score: float) -> Dict[str, Any]:
        return {"reply": reply, "method_used": "dataframe_query", "score": score}

    def _limited_reply(self, score: float = 0.8) -> Dict[str, Any]:
        return self._dataframe_reply(
            "Data untuk kombinasi tersebut terbatas, jadi saya tidak ingin mengarang angka.",
            score,
        )

    def _complete_route_reply(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        asal = entities["asal"]
        tujuan = entities["tujuan"]
        kelas = entities["kelas"]
        if asal == tujuan:
            return self._dataframe_reply(
                "Kota asal dan tujuan harus dua kota yang berbeda. Coba sebutkan rute seperti Delhi ke Mumbai.",
                0.9,
            )

        result = self.dm.get_dashboard_data(asal, tujuan, kelas)
        summary = result.get("summary", {})
        window = summary.get("waktu_aman_beli") or {}
        if window.get("start") is None or window.get("end") is None:
            return self._limited_reply(0.9)

        smaller = min(int(window["start"]), int(window["end"]))
        larger = max(int(window["start"]), int(window["end"]))
        safe_price = summary.get("harga_aman")
        urgent_price = summary.get("harga_dadakan")
        percentage = summary.get("persentase_hemat")
        if safe_price is None or urgent_price is None or percentage is None:
            return self._limited_reply(0.9)

        saved = max(0, round(float(urgent_price) - float(safe_price)))
        class_note = "" if entities["kelas_disebut"] else " (kelas Economy; sebut 'bisnis' untuk kelas Business)"
        percentage_text = f"{float(percentage):.1f}".replace(".", ",")
        reply = (
            f"Waktu terbaik beli untuk rute {asal} ke {tujuan} untuk kelas {kelas} adalah {smaller}-{larger} hari sebelum berangkat. "
            f"Harga rata-rata di rentang itu sekitar INR {self._number(safe_price)}, "
            f"sedangkan jika beli mepet (1-3 hari sebelum berangkat) sekitar INR {self._number(urgent_price)}. "
            f"Kamu bisa hemat sekitar INR {self._number(saved)} atau {percentage_text} persen "
            f"dengan memilih waktu lebih awal{class_note}. "
            "(data penerbangan domestik India, harga dalam INR)"
        )
        return self._dataframe_reply(reply, 0.9)

    def _single_city_reply(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        frame = self._frame()
        city = entities["asal"] or entities["tujuan"]
        if frame is None:
            return self._limited_reply()
        city_frame = frame[
            ((frame["source_city"] == city) | (frame["destination_city"] == city))
            & (frame["class"] == entities["kelas"])
        ]
        early = city_frame[city_frame["days_left"].between(15, 35)]
        urgent = city_frame[city_frame["days_left"].between(1, 3)]
        windows = []
        for start in range(1, 46):
            values = city_frame[city_frame["days_left"].between(start, start + 4)]["price"]
            if not values.empty:
                windows.append((float(values.mean()), start, start + 4))
        if early.empty or urgent.empty or not windows:
            return self._limited_reply()

        _, start, end = min(windows)
        early_price = float(early["price"].mean())
        urgent_price = float(urgent["price"].mean())
        saved = round(urgent_price - early_price)
        percentage = round(saved / urgent_price * 100) if urgent_price else 0
        direction = "menuju" if entities["tujuan"] else "dari"
        reply = (
            f"Untuk penerbangan {direction} {city}, harga rata-rata beli lebih awal (15-35 hari sebelum berangkat) "
            f"sekitar INR {self._number(early_price)}, sedangkan beli mepet sekitar INR {self._number(urgent_price)}. "
            f"Selisihnya sekitar INR {self._number(saved)} atau {percentage} persen. "
            f"Rentang 5 hari termurah adalah {start}-{end} hari sebelum berangkat."
        )
        return self._dataframe_reply(reply, 0.8)

    def _airline_reply(self, entities: Dict[str, Any]) -> Dict[str, Any]:
        frame = self._frame()
        if frame is None:
            return self._limited_reply()
        class_frame = frame[frame["class"] == entities["kelas"]]
        airline_frame = class_frame[class_frame["airline"] == entities["airline"]]
        if airline_frame.empty or class_frame.empty:
            return self._limited_reply()

        airline_price = float(airline_frame["price"].mean())
        all_price = float(class_frame["price"].mean())
        difference = round(airline_price - all_price)
        percentage = round(abs(difference) / all_price * 100) if all_price else 0
        comparison = "lebih mahal" if difference > 0 else "lebih hemat"
        reply = (
            f"Rata-rata harga {entities['airline']} untuk kelas {entities['kelas']} sekitar INR {self._number(airline_price)}, "
            f"sedangkan rata-rata semua maskapai sekitar INR {self._number(all_price)}. "
            f"Maskapai ini {comparison} sekitar INR {self._number(abs(difference))} atau {percentage} persen."
        )
        return self._dataframe_reply(reply, 0.8)

    def _respond_dataframe(self, message: str) -> Optional[Dict[str, Any]]:
        entities = self._entities(message)
        has_city = entities["asal"] is not None or entities["tujuan"] is not None
        if entities["asal"] and entities["tujuan"]:
            return self._complete_route_reply(entities)
        if has_city:
            return self._single_city_reply(entities)
        if entities["airline"]:
            return self._airline_reply(entities)
        if entities["keyword"]:
            return self._dataframe_reply(
                "Rute mana? Misalnya: Delhi ke Mumbai.",
                0.5,
            )
        return None

    def respond(self, message: str) -> Dict[str, Any]:
        """Menghasilkan respons intent dengan skor kemiripan tertinggi."""
        dataframe_response = self._respond_dataframe(message or "")
        if dataframe_response is not None:
            return dataframe_response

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
