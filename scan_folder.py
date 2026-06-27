"""
scan_folder.py — CodeMatch API-based Scanner
=============================================
Sends all .cpp files in ./submissions to a running Flask server.

⚡ NOTE: You DON'T need this if you use plagiarism_check.py (standalone).
   This script requires the Flask server (app.py) to be running first.

Usage:
  Step 1)  python app.py            (keep this terminal open)
  Step 2)  python scan_folder.py    (in a new terminal)
"""

import os
import sys
import requests

# ── Configuration ──────────────────────────────────────────────
# Always resolve relative to THIS script's location, not CWD
SCRIPT_DIR    = os.path.dirname(os.path.abspath(__file__))
TARGET_FOLDER = os.path.join(SCRIPT_DIR, "submissions")   # ← FIXED: absolute path
SERVER_URL    = "http://127.0.0.1:5000/api/batch-compare"
THRESHOLD     = 60.0


def run_folder_scan():
    # ── Check folder ───────────────────────────────────────────
    if not os.path.isdir(TARGET_FOLDER):
        print(f"[Error] Folder not found: {TARGET_FOLDER}")
        print(f"  Fix: mkdir {TARGET_FOLDER}  then put .cpp files inside")
        sys.exit(1)

    # ── Collect .cpp files ────────────────────────────────────
    payload_files = []
    print(f"Scanning: {TARGET_FOLDER}")

    for filename in sorted(os.listdir(TARGET_FOLDER)):
        if not filename.lower().endswith(".cpp"):
            continue
        path = os.path.join(TARGET_FOLDER, filename)
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            payload_files.append({"name": filename, "content": content})
            print(f"  ✓ Loaded: {filename}")
        except Exception as e:
            print(f"  ✗ Skipped {filename}: {e}")

    if len(payload_files) < 2:
        print(f"[Error] Need at least 2 .cpp files, found {len(payload_files)}")
        sys.exit(1)

    # ── Send to server ─────────────────────────────────────────
    print(f"\nSending {len(payload_files)} files to server at {SERVER_URL} ...")
    try:
        resp   = requests.post(SERVER_URL,
                               json={"files": payload_files, "threshold": THRESHOLD},
                               timeout=30)
        result = resp.json()
    except requests.exceptions.ConnectionError:
        print(f"\n[Error] Cannot reach server at {SERVER_URL}")
        print("  Fix: Open a NEW terminal and run:  python app.py")
        print("       Then run this script again.")
        sys.exit(1)
    except Exception as e:
        print(f"[Error] Request failed: {e}")
        sys.exit(1)

    if not result.get("success"):
        print(f"[Server Error] {result.get('error')}")
        sys.exit(1)

    # ── Print report ───────────────────────────────────────────
    W = 65
    print(f"\n{'=' * W}")
    print(f"{'CODEMATCH SCANNER REPORT':^{W}}")
    print(f"{'=' * W}")
    print(f"  Total Submissions Scanned : {result['total_files_scanned']}")
    print(f"  Threshold Used            : {result['threshold_used']}%")
    print(f"  Flagged Pairs             : {result['flagged_pairs_count']}")

    if result["flagged_pairs_count"] == 0:
        print("\n  ✓ All submissions look original.\n")
    else:
        print(f"\n  🚨 SUSPICIOUS MATCHES (Similarity ≥ {THRESHOLD}%)")
        print(f"  {'-' * (W-2)}")
        print(f"  {'File A':<22} {'File B':<22} {'Sim%':>6}  {'LCS Len':>8}")
        print(f"  {'-' * (W-2)}")
        for p in result["suspect_pairs"]:
            print(f"  {p['file_a']:<22} {p['file_b']:<22} "
                  f"{p['similarity']:>5.1f}%  {p.get('shared_logic_length', '?'):>8}")
        print(f"  {'-' * (W-2)}")

    print(f"{'=' * W}\n")


if __name__ == "__main__":
    run_folder_scan()
