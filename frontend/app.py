from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import requests
import os
from datetime import date

app = Flask(__name__)
app.secret_key = "change-me-in-production"

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_transactions(type_filter=None, search=None):
    params = {}
    if type_filter:
        params["type"] = type_filter
    if search:
        params["search"] = search
    resp = requests.get(f"{API_BASE}/transactions", params=params)
    resp.raise_for_status()
    return resp.json()


# ---------------------------------------------------------------------------
# Browser-facing proxy so client-side JS never has to know the FastAPI URL
# ---------------------------------------------------------------------------

@app.route("/api/transactions")
def api_transactions():
    data = _get_transactions(
        type_filter=request.args.get("type"),
        search=request.args.get("search"),
    )
    return jsonify(data)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    summary = requests.get(f"{API_BASE}/summary").json()
    transactions = _get_transactions()[:5]
    return render_template("index.html", summary=summary, transactions=transactions)


@app.route("/history")
def history():
    return render_template("history.html")


@app.route("/upload", methods=["GET", "POST"])
def upload_csv():
    result = None
    error = None
    if request.method == "POST":
        f = request.files.get("file")
        if not f or not f.filename:
            error = "No file selected."
        elif not f.filename.endswith(".csv"):
            error = "Only .csv files are accepted."
        else:
            resp = requests.post(
                f"{API_BASE}/import/csv",
                files={"file": (f.filename, f.stream, "text/csv")},
            )
            if resp.ok:
                data = resp.json()
                result = f"Imported {data['imported']} transactions from {data['filename']}."
            else:
                detail = resp.json().get("detail", "Upload failed.")
                error = detail if isinstance(detail, str) else str(detail)
    return render_template("upload.html", result=result, error=error)


@app.route("/add", methods=["GET", "POST"])
def add_transaction():
    if request.method == "POST":
        payload = {
            "date": request.form["date"],
            "amount": float(request.form["amount"]),
            "category": request.form["category"],
            "description": request.form.get("description", ""),
            "type": request.form["type"],
        }
        resp = requests.post(f"{API_BASE}/transactions", json=payload)
        if resp.status_code == 201:
            flash("Transaction added.", "success")
            return redirect(url_for("index"))
        flash("Error adding transaction.", "danger")
    return render_template("add.html", today=date.today().isoformat())


@app.route("/delete/<int:tx_id>", methods=["POST"])
def delete_transaction(tx_id):
    requests.delete(f"{API_BASE}/transactions/{tx_id}")
    flash("Transaction deleted.", "info")
    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    app.run(host="0.0.0.0", port=port, debug=True)
