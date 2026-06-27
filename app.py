"""
app.py — CodeMatch Flask API
============================
Two endpoints:
  POST /api/compare       — single pair comparison
  POST /api/batch-compare — full N×N matrix, returns flagged pairs

Start:  python app.py
Test:   python test_server.py
Scan:   python plagiarism_check.py   (no server needed — preferred)
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from sa_wrapper import SuffixAutomaton
import re

app = Flask(__name__)
CORS(app)

MAX_INPUT_CHARS = 100_000   # hard limit matching C++ MAXN


# ══════════════════════════════════════════════════════════════
#  Sanitizer
# ══════════════════════════════════════════════════════════════
def sanitize_code(code: str) -> str:
    """
    1. Strip single-line comments  (// ...)
    2. Strip multi-line comments   (/* ... */)
    3. Keep only lowercase a-z
    """
    code = re.sub(r"//.*",       "",  code)
    code = re.sub(r"/\*.*?\*/",  "",  code, flags=re.DOTALL)
    return re.sub(r"[^a-z]",     "",  code.lower())


def safe_sanitize(code: str) -> str:
    """Sanitize + enforce length cap."""
    cleaned = sanitize_code(code)
    if len(cleaned) > MAX_INPUT_CHARS:
        cleaned = cleaned[:MAX_INPUT_CHARS]
    return cleaned


# ══════════════════════════════════════════════════════════════
#  Endpoints
# ══════════════════════════════════════════════════════════════
@app.route("/api/compare", methods=["POST"])
def compare_files():
    """Compare exactly two code snippets."""
    try:
        data      = request.get_json(force=True)
        raw1      = data.get("code1", "")
        raw2      = data.get("code2", "")

        clean1    = safe_sanitize(raw1)
        clean2    = safe_sanitize(raw2)

        if not clean1 or not clean2:
            return jsonify({"success": False,
                            "error": "One or both inputs are empty after sanitization"}), 400

        sa        = SuffixAutomaton()
        similarity           = sa.compare(clean1, clean2)
        lcs_len, lcs_str     = sa.find_lcs(clean1, clean2)

        return jsonify({
            "success":              True,
            "similarity_percentage": round(similarity, 2),
            "longest_match_length":  lcs_len,
            "longest_match_string":  lcs_str,
            "is_suspicious":         similarity >= 60.0,
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/batch-compare", methods=["POST"])
def batch_compare():
    """
    Input:  { "files": [{"name": "f1.cpp", "content": "..."}, ...],
               "threshold": 60.0  (optional) }
    Output: flagged pairs sorted by similarity descending.
    """
    try:
        data      = request.get_json(force=True)
        files     = data.get("files", [])
        threshold = float(data.get("threshold", 60.0))

        n = len(files)
        if n < 2:
            return jsonify({"success": False,
                            "error": "Need at least 2 files"}), 400

        # Pre-sanitize everything once
        sanitized = [
            {"name": f["name"], "clean": safe_sanitize(f.get("content", ""))}
            for f in files
        ]

        sa            = SuffixAutomaton()
        suspect_pairs = []

        for i in range(n):
            for j in range(i + 1, n):
                c1 = sanitized[i]["clean"]
                c2 = sanitized[j]["clean"]

                if not c1 or not c2:
                    continue

                sim = sa.compare(c1, c2)

                if sim >= threshold:
                    lcs_len, _ = sa.find_lcs(c1, c2)
                    suspect_pairs.append({
                        "file_a":             sanitized[i]["name"],
                        "file_b":             sanitized[j]["name"],
                        "similarity":         round(sim, 2),
                        "shared_logic_length": lcs_len,
                    })

        suspect_pairs.sort(key=lambda x: x["similarity"], reverse=True)

        return jsonify({
            "success":            True,
            "total_files_scanned": n,
            "threshold_used":     threshold,
            "flagged_pairs_count": len(suspect_pairs),
            "suspect_pairs":      suspect_pairs,
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"})


if __name__ == "__main__":
    print("Starting CodeMatch API on http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
