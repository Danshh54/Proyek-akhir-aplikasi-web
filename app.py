from flask import Flask, jsonify, render_template, request
import pandas as pd

from core.database import init_db
from core.data_manager import FlightDataManager


app = Flask(__name__)
init_db()
dm = FlightDataManager("data/Clean_Dataset.csv")
data_manager = dm


@app.route("/")
def index():
    return render_template(
        "index.html",
        stats=dm.get_global_stats(),
        source_cities=sorted(dm.data["source_city"].unique()),
        destination_cities=sorted(dm.data["destination_city"].unique()),
        classes=sorted(dm.data["class"].unique()),
        selected_asal=request.args.get("asal", ""),
        selected_tujuan=request.args.get("tujuan", ""),
        selected_kelas=request.args.get("kelas", ""),
    )


@app.route("/dashboard")
def dashboard():
    selected_asal = request.args.get("asal", "")
    selected_tujuan = request.args.get("tujuan", "")
    selected_kelas = request.args.get("kelas", "")
    if not any((selected_asal, selected_tujuan, selected_kelas)):
        preferred = ("Delhi", "Mumbai", "Economy")
        valid = dm.data[
            (dm.data["source_city"] == preferred[0])
            & (dm.data["destination_city"] == preferred[1])
            & (dm.data["class"] == preferred[2])
        ]
        if valid.empty:
            preferred = tuple(dm.data[["source_city", "destination_city", "class"]].drop_duplicates().iloc[0])
        selected_asal, selected_tujuan, selected_kelas = preferred

    return render_template(
        "dashboard.html",
        source_cities=sorted(dm.data["source_city"].unique()),
        destination_cities=sorted(dm.data["destination_city"].unique()),
        classes=sorted(dm.data["class"].unique()),
        airlines=sorted(dm.data["airline"].unique()),
        stops=sorted(dm.data["stops"].unique()),
        selected_asal=selected_asal,
        selected_tujuan=selected_tujuan,
        selected_kelas=selected_kelas,
    )


@app.route("/api/dashboard-data", methods=["GET"])
def dashboard_data():
    asal = request.args.get("asal", "").strip()
    tujuan = request.args.get("tujuan", "").strip()
    kelas = request.args.get("kelas", "").strip()

    if not asal or not tujuan or not kelas:
        return jsonify({"error": "Parameter asal, tujuan, dan kelas wajib diisi."}), 400
    if asal == tujuan:
        return jsonify({"error": "Kota asal dan tujuan harus berbeda."}), 400

    result = dm.get_dashboard_data(asal, tujuan, kelas)
    frame = dm.data[
        (dm.data["source_city"] == asal)
        & (dm.data["destination_city"] == tujuan)
        & (dm.data["class"] == kelas)
    ]
    departure_order = ["Early_Morning", "Morning", "Afternoon", "Evening", "Night", "Late_Night"]
    departure = frame.groupby("departure_time", as_index=False)["price"].mean()
    departure["departure_time"] = pd.Categorical(
        departure["departure_time"], categories=departure_order, ordered=True
    )
    departure = departure.sort_values("departure_time")
    result["chart"]["rata_rata_jam_berangkat"] = departure.rename(
        columns={"departure_time": "jam_berangkat", "price": "harga"}
    ).to_dict("records")
    return jsonify(result)


@app.route("/api/simulate", methods=["POST"])
def simulate():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Body request wajib berupa JSON yang valid."}), 400

    required_fields = ["asal", "tujuan", "airline", "kelas", "stops", "days_left"]
    missing_fields = [
        field for field in required_fields
        if field not in payload
        or payload[field] is None
        or (isinstance(payload[field], str) and not payload[field].strip())
    ]
    if missing_fields:
        return jsonify({
            "error": f"Field wajib diisi: {', '.join(missing_fields)}."
        }), 400

    days_left = payload["days_left"]
    if isinstance(days_left, bool) or not isinstance(days_left, int) or not 1 <= days_left <= 49:
        return jsonify({
            "error": "days_left harus berupa bilangan bulat antara 1 sampai 49."
        }), 400

    if payload["asal"] == payload["tujuan"]:
        return jsonify({"error": "Kota asal dan tujuan tidak boleh sama."}), 400

    dataset_fields = {
        "asal": "source_city",
        "tujuan": "destination_city",
        "airline": "airline",
        "kelas": "class",
        "stops": "stops",
    }
    for request_field, dataset_field in dataset_fields.items():
        value = payload[request_field]
        if not isinstance(value, str) or value not in set(dm.data[dataset_field].dropna()):
            return jsonify({
                "error": f"Nilai {request_field} '{value}' tidak ditemukan di dataset."
            }), 400

    result = dm.simulate_safe_booking(
        payload["asal"],
        payload["tujuan"],
        payload["airline"],
        payload["kelas"],
        payload["stops"],
        days_left,
    )
    return jsonify(result)


@app.route("/chat")
def chat():
    return "Chat Flight-Smart"


if __name__ == "__main__":
    app.run(debug=True)
