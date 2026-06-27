"""
plagiarism_check.py  — CodeMatch Standalone Scanner
====================================================
Usage:  python plagiarism_check.py
        python plagiarism_check.py --folder my_folder
        python plagiarism_check.py --threshold 70

No Flask server needed. Reads .cpp files from the submissions folder,
runs every pair through the Suffix Automaton engine, and prints + saves a full report.
"""

import os
import re
import sys
import argparse
import time
from itertools import combinations
from datetime import datetime

# ─── import our wrapper (must be in same directory) ───────────
try:
    from sa_wrapper import SuffixAutomaton
except SystemExit:
    sys.exit(1)  # sa_wrapper already printed the error

# ─── Console colour helpers (work on Windows 10+ too) ─────────
RED    = "\033[91m"
YELLOW = "\033[93m"
GREEN  = "\033[92m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"

try:
    import ctypes
    ctypes.windll.kernel32.SetConsoleMode(
        ctypes.windll.kernel32.GetStdHandle(-11), 7)
except Exception:
    pass  # Not Windows or no need — colours still work fine


# ══════════════════════════════════════════════════════════════
#   SANITIZER  — strips everything the C++ engine cannot handle
# ══════════════════════════════════════════════════════════════
def sanitize(code: str) -> str:
    """
    Pipeline:
      1. Remove single-line comments  ( // ... )
      2. Remove multi-line comments   ( /* ... */ )
      3. Strip ALL non-alphabetical characters and lowercase
    Result: pure a-z string, safe to pass directly into C++.
    """
    code = re.sub(r"//.*",            "",  code)
    code = re.sub(r"/\*.*?\*/",       "",  code, flags=re.DOTALL)
    code = re.sub(r"[^a-zA-Z]",       " ", code)  # keep spaces for now
    code = re.sub(r"\b\w{1,2}\b",    "",  code)   # drop 1-2 char tokens (i,j,n)
    code = re.sub(r"[^a-z]",          "",  code.lower())
    return code


# ══════════════════════════════════════════════════════════════
#   FILE SCANNER
# ══════════════════════════════════════════════════════════════
def load_submissions(folder: str) -> list[dict]:
    """Read every .cpp file in folder. Returns list of {name, raw, clean}."""
    if not os.path.isdir(folder):
        print(f"{RED}[Error]{RESET} Folder not found: {os.path.abspath(folder)}")
        print(f"  Create it and put .cpp files inside:  mkdir {folder}")
        sys.exit(1)

    files = []
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(".cpp"):
            continue
        path = os.path.join(folder, name)
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                raw = f.read()
            cleaned = sanitize(raw)
            if not cleaned:
                print(f"{YELLOW}[Skip]{RESET} {name} — empty after sanitization")
                continue
            files.append({"name": name, "raw": raw, "clean": cleaned})
        except Exception as e:
            print(f"{YELLOW}[Skip]{RESET} {name} — could not read: {e}")

    return files


# ══════════════════════════════════════════════════════════════
#   COMPARISON ENGINE
# ══════════════════════════════════════════════════════════════
def run_comparison(files: list[dict], threshold: float) -> dict:
    """
    Compare every pair. Returns:
      {
        pairs: [ {a, b, similarity, lcs_len, flagged}, ... ],
        suspicious: [ ...flagged ones... ]
      }
    """
    sa      = SuffixAutomaton()
    pairs   = []
    total   = len(files) * (len(files) - 1) // 2
    done    = 0

    for i, j in combinations(range(len(files)), 2):
        done += 1
        f1, f2 = files[i], files[j]

        # Progress bar
        bar_len  = 30
        filled   = int(bar_len * done / total)
        bar      = "█" * filled + "░" * (bar_len - filled)
        print(f"\r  [{bar}] {done}/{total}  {f1['name']} ↔ {f2['name'][:20]}       ",
              end="", flush=True)

        # ── Core comparison ──
        sim     = sa.compare(f1["clean"], f2["clean"])
        lcs_len, _ = sa.find_lcs(f1["clean"], f2["clean"])
        flagged = sim >= threshold

        pairs.append({
            "a":          f1["name"],
            "b":          f2["name"],
            "similarity": round(sim, 2),
            "lcs_len":    lcs_len,
            "flagged":    flagged,
        })

    print()  # end progress line
    suspicious = sorted([p for p in pairs if p["flagged"]],
                        key=lambda x: x["similarity"], reverse=True)
    clean      = sorted([p for p in pairs if not p["flagged"]],
                        key=lambda x: x["similarity"], reverse=True)
    return {"pairs": pairs, "suspicious": suspicious, "clean": clean}


# ══════════════════════════════════════════════════════════════
#   REPORT PRINTER
# ══════════════════════════════════════════════════════════════
def severity(sim: float) -> tuple[str, str]:
    if sim >= 80: return f"{RED}🚨 CRITICAL{RESET}", "🚨 CRITICAL"
    if sim >= 60: return f"{YELLOW}⚠  HIGH    {RESET}", "⚠  HIGH"
    return f"{YELLOW}~  MEDIUM  {RESET}", "~  MEDIUM"


def print_report(files: list[dict], results: dict,
                 threshold: float, folder: str, elapsed: float):
    n_files = len(files)
    n_pairs = len(results["pairs"])
    n_susp  = len(results["suspicious"])

    W = 65  # table width

    print()
    print(f"{BOLD}{'═' * W}{RESET}")
    print(f"{BOLD}{'CODEMATCH — PLAGIARISM DETECTION REPORT':^{W}}{RESET}")
    print(f"{BOLD}{'═' * W}{RESET}")
    print(f"  Folder   : {os.path.abspath(folder)}")
    print(f"  Threshold: {threshold}%  |  Scanned: {n_files} files  |  "
          f"Pairs checked: {n_pairs}  |  Time: {elapsed:.2f}s")
    print(f"  Run at   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'─' * W}")

    # ── Flagged Pairs ──────────────────────────────────────────
    if results["suspicious"]:
        print(f"\n  {RED}{BOLD}🚨 SUSPICIOUS PAIRS  (similarity ≥ {threshold}%){RESET}")
        print(f"  {'─' * (W-2)}")
        hdr = f"  {'#':<4} {'File A':<22} {'File B':<22} {'Sim %':>6}  {'Severity'}"
        print(f"{BOLD}{hdr}{RESET}")
        print(f"  {'─' * (W-2)}")
        for rank, p in enumerate(results["suspicious"], 1):
            icon, _ = severity(p["similarity"])
            print(f"  {rank:<4} {p['a']:<22} {p['b']:<22} {p['similarity']:>5.1f}%  {icon}")
        print(f"  {'─' * (W-2)}")
    else:
        print(f"\n  {GREEN}✓  No suspicious pairs found above {threshold}% threshold.{RESET}")

    # ── Clean Pairs ────────────────────────────────────────────
    if results["clean"]:
        print(f"\n  {GREEN}✓  CLEAN PAIRS  (similarity < {threshold}%){RESET}")
        print(f"  {'─' * (W-2)}")
        hdr2 = f"  {'File A':<26} {'File B':<26} {'Sim %':>6}"
        print(f"{DIM}{hdr2}{RESET}")
        print(f"  {'─' * (W-2)}")
        for p in results["clean"]:
            print(f"{DIM}  {p['a']:<26} {p['b']:<26} {p['similarity']:>5.1f}%{RESET}")
        print(f"  {'─' * (W-2)}")

    # ── Summary ────────────────────────────────────────────────
    print(f"\n  {'─' * (W-2)}")
    print(f"  SUMMARY:  {n_susp} flagged  /  {n_pairs - n_susp} clean  /  "
          f"{n_pairs} total pairs")
    print(f"{'═' * W}\n")


# ══════════════════════════════════════════════════════════════
#   REPORT SAVER  (plain text, no colour codes)
# ══════════════════════════════════════════════════════════════
def save_report(files: list[dict], results: dict,
                threshold: float, folder: str, elapsed: float,
                out_path: str):
    W = 65
    lines = []
    lines.append("=" * W)
    lines.append(f"{'CODEMATCH — PLAGIARISM DETECTION REPORT':^{W}}")
    lines.append("=" * W)
    lines.append(f"  Folder   : {os.path.abspath(folder)}")
    lines.append(f"  Threshold: {threshold}%  |  Files: {len(files)}  |  "
                 f"Pairs: {len(results['pairs'])}  |  Time: {elapsed:.2f}s")
    lines.append(f"  Run at   : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("-" * W)

    if results["suspicious"]:
        lines.append(f"\n  SUSPICIOUS PAIRS (similarity >= {threshold}%)")
        lines.append(f"  {'-' * (W-2)}")
        lines.append(f"  {'#':<4} {'File A':<22} {'File B':<22} {'Sim %':>6}  Severity")
        lines.append(f"  {'-' * (W-2)}")
        for rank, p in enumerate(results["suspicious"], 1):
            _, sev = severity(p["similarity"])
            lines.append(f"  {rank:<4} {p['a']:<22} {p['b']:<22} {p['similarity']:>5.1f}%  {sev}")
        lines.append(f"  {'-' * (W-2)}")
    else:
        lines.append(f"\n  No suspicious pairs found (threshold = {threshold}%).")

    if results["clean"]:
        lines.append(f"\n  CLEAN PAIRS (similarity < {threshold}%)")
        lines.append(f"  {'-' * (W-2)}")
        lines.append(f"  {'File A':<26} {'File B':<26} {'Sim %':>6}")
        lines.append(f"  {'-' * (W-2)}")
        for p in results["clean"]:
            lines.append(f"  {p['a']:<26} {p['b']:<26} {p['similarity']:>5.1f}%")
        lines.append(f"  {'-' * (W-2)}")

    lines.append(f"\n  SUMMARY: {len(results['suspicious'])} flagged / "
                 f"{len(results['pairs']) - len(results['suspicious'])} clean / "
                 f"{len(results['pairs'])} total pairs")
    lines.append("=" * W)

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"  📄 Report saved → {os.path.abspath(out_path)}\n")


# ══════════════════════════════════════════════════════════════
#   ENTRY POINT
# ══════════════════════════════════════════════════════════════
def main():
    # ── CLI args ───────────────────────────────────────────────
    parser = argparse.ArgumentParser(
        description="CodeMatch — Offline plagiarism scanner for C++ submissions")
    parser.add_argument("--folder",    default="submissions",
                        help="Folder containing .cpp files (default: submissions)")
    parser.add_argument("--threshold", type=float, default=60.0,
                        help="Similarity %% above which a pair is flagged (default: 60)")
    parser.add_argument("--out",       default="plagiarism_report.txt",
                        help="Output report file (default: plagiarism_report.txt)")
    args = parser.parse_args()

    # ── Resolve folder relative to THIS script, not CWD ───────
    script_dir = os.path.dirname(os.path.abspath(__file__))
    folder     = os.path.join(script_dir, args.folder)

    print(f"\n{BOLD}{'='*65}{RESET}")
    print(f"{BOLD}{'  CODEMATCH — Code Plagiarism Detector':}{RESET}")
    print(f"{BOLD}{'='*65}{RESET}")
    print(f"  Folder    : {folder}")
    print(f"  Threshold : {args.threshold}%\n")

    # ── Load files ─────────────────────────────────────────────
    print("  Loading submissions...")
    files = load_submissions(folder)

    if len(files) < 2:
        print(f"{RED}  Need at least 2 .cpp files to compare. Found: {len(files)}{RESET}")
        sys.exit(1)

    print(f"  {GREEN}✓{RESET} Loaded {len(files)} files: {', '.join(f['name'] for f in files)}\n")

    # ── Run engine ─────────────────────────────────────────────
    print("  Running comparisons...")
    start   = time.time()
    results = run_comparison(files, args.threshold)
    elapsed = time.time() - start

    # ── Print & save report ────────────────────────────────────
    print_report(files, results, args.threshold, folder, elapsed)
    out_path = os.path.join(script_dir, args.out)
    save_report(files, results, args.threshold, folder, elapsed, out_path)


if __name__ == "__main__":
    main()
