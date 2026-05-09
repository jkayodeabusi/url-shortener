# app.py
# Same as Project 3 but with two deployment-ready changes:
#   1. PORT is read from environment variable (Railway sets this automatically)
#   2. HOST is set to 0.0.0.0 so the server accepts connections from the internet
#      (not just localhost)

from flask import Flask, request, jsonify, redirect
import string
import random
import datetime
import os
# os is now actively used — we read environment variables with os.environ.get()

from database import get_connection, init_db

app = Flask(__name__)

CHARACTERS = string.ascii_letters + string.digits


# ─── Helper Function ──────────────────────────────────────────────────────────

def generate_short_code(length=6):
    """Generates a random 6-character alphanumeric code."""
    return "".join(random.choices(CHARACTERS, k=length))


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/shorten", methods=["POST"])
def shorten_url():
    """
    POST /shorten
    Client sends:   { "url": "https://www.google.com/very/long/url" }
    Server responds: { "short_url": "https://your-app.railway.app/r/aB3xYz" }
    """
    data = request.get_json()

    if not data or not data.get("url"):
        return jsonify({"error": "url is required"}), 400

    original_url = data["url"]

    if not original_url.startswith("http://") and not original_url.startswith("https://"):
        return jsonify({"error": "url must start with http:// or https://"}), 400

    conn = get_connection()

    while True:
        code = generate_short_code()
        existing = conn.execute(
            "SELECT id FROM urls WHERE short_code = ?", (code,)
        ).fetchone()
        if existing is None:
            break

    created_at = datetime.datetime.utcnow().isoformat()

    conn.execute(
        "INSERT INTO urls (original_url, short_code, created_at) VALUES (?, ?, ?)",
        (original_url, code, created_at)
    )
    conn.commit()
    conn.close()

    # Read the base URL from environment variable.
    # On Railway, BASE_URL will be set to your real domain e.g. "https://your-app.railway.app"
    # Locally it falls back to "http://localhost:5000"
    base_url = os.environ.get("BASE_URL", "http://localhost:5000")
    # os.environ.get("KEY", default) → reads env var named KEY
    #                                  returns default if KEY doesn't exist
    # This is the RIGHT way to handle config that changes between environments.

    short_url = f"{base_url}/r/{code}"

    return jsonify({
        "short_url":    short_url,
        "code":         code,
        "original_url": original_url,
        "created_at":   created_at
    }), 201


@app.route("/r/<code>", methods=["GET"])
def redirect_to_url(code):
    """GET /r/<code> — redirects to the original URL and tracks the hit."""
    conn = get_connection()

    row = conn.execute(
        "SELECT * FROM urls WHERE short_code = ?", (code,)
    ).fetchone()

    if row is None:
        conn.close()
        return jsonify({"error": "short code not found"}), 404

    conn.execute(
        "UPDATE urls SET hit_count = hit_count + 1 WHERE short_code = ?",
        (code,)
    )
    conn.commit()
    conn.close()

    return redirect(row["original_url"])


@app.route("/stats/<code>", methods=["GET"])
def get_stats(code):
    """GET /stats/<code> — returns click stats for a short link."""
    conn = get_connection()

    row = conn.execute(
        "SELECT * FROM urls WHERE short_code = ?", (code,)
    ).fetchone()

    conn.close()

    if row is None:
        return jsonify({"error": "short code not found"}), 404

    base_url = os.environ.get("BASE_URL", "http://localhost:5000")

    return jsonify({
        "code":         row["short_code"],
        "original_url": row["original_url"],
        "short_url":    f"{base_url}/r/{row['short_code']}",
        "hit_count":    row["hit_count"],
        "created_at":   row["created_at"]
    }), 200


@app.route("/", methods=["GET"])
def home():
    """
    GET /
    A simple health check route — confirms the API is running.
    Railway and most cloud platforms ping this to verify the app is alive.
    Always good practice to have a root route.
    """
    return jsonify({
        "message": "URL Shortener API is running",
        "endpoints": [
            "POST /shorten",
            "GET  /r/<code>",
            "GET  /stats/<code>"
        ]
    }), 200


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()

    port = int(os.environ.get("PORT", 5000))
    # Railway sets a PORT environment variable automatically.
    # We read it here so our app listens on the right port.
    # Locally PORT isn't set so it falls back to 5000.
    # int() converts the string "5000" to the integer 5000 — app.run() needs an int.

    app.run(host="0.0.0.0", port=port, debug=False)
    # host="0.0.0.0" → listen on ALL network interfaces, not just localhost.
    #                   This is required for cloud deployment — without it
    #                   the server only accepts connections from the same machine.
    # debug=False     → NEVER run debug mode in production.
