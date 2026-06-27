# CodeMatch — Code Plagiarism Detection System

## ⚡ Quick Start (One Command)

```
python plagiarism_check.py
```

That's it. Put `.cpp` files in `submissions/` and run. No server needed.

---

## Folder Structure (Required)

```
CodeMatch/
├── suffix_automaton.dll        ← your compiled C++ engine (Windows)
│                                   OR libsuffix_automaton.so (Linux)
├── suffix_automaton.cpp        ← C++ source
├── suffix_automaton.h          ← C++ header
├── sa_wrapper.py               ← Python ↔ C++ bridge
├── plagiarism_check.py         ← ⭐ MAIN SCRIPT (no server needed)
├── app.py                      ← Flask API (optional, for web use)
├── scan_folder.py              ← API-based scanner (needs app.py running)
├── test_server.py              ← Quick API test
└── submissions/                ← PUT STUDENT .cpp FILES HERE
    ├── student1.cpp
    ├── student2.cpp
    └── student3.cpp
```

---

## All Bugs Fixed (Changelog)

### Bug 1 — `sa_wrapper.py`: Wrong DLL path
**Old:**
```python
lib_path = os.path.join(base_dir, '..', 'core', 'suffix_automaton.dll')
```
This looked for the DLL one level up in a `core/` folder that doesn't exist.

**Fix:** Smart loader that tries the same folder first, then fallbacks:
```python
# Tries: same dir → ./core/ → ../core/ → gives clear error if not found
```

---

### Bug 2 — `scan_folder.py`: Relative path breaks when run from wrong directory
**Old:**
```python
TARGET_FOLDER = './submissions'   # breaks if you cd to a different folder first
```
**Fix:** Always resolve relative to the script's own location:
```python
SCRIPT_DIR    = os.path.dirname(os.path.abspath(__file__))
TARGET_FOLDER = os.path.join(SCRIPT_DIR, "submissions")
```

---

### Bug 3 — `scan_folder.py`: Requires Flask server to be running separately
**Old:** `scan_folder.py` would crash immediately with a connection error if `app.py` wasn't running first. No helpful message.

**Fix:** Clear error message tells you exactly what to do + added `plagiarism_check.py` which needs NO server at all.

---

### Bug 4 — `scan_folder.py`: Silent crash on connection failure
**Old:** `except Exception as e: print(f"Failed to establish connection: {e}")` — buried the real reason.

**Fix:** Separate `except requests.exceptions.ConnectionError` with exact fix instructions.

---

### Improvement — `sa_wrapper.py`: Input size guard
Added `MAX_INPUT = 100_000` check matching the C++ `MAXN` constant. Without this, passing a huge file could silently overflow the C++ array.

---

## Usage

### Option A — Standalone (Recommended)
```bash
# Basic run with defaults (threshold = 60%)
python plagiarism_check.py

# Custom folder
python plagiarism_check.py --folder my_submissions

# Custom threshold
python plagiarism_check.py --threshold 75

# Custom output file
python plagiarism_check.py --out report_jan.txt

# All options
python plagiarism_check.py --folder submissions --threshold 70 --out report.txt
```

### Option B — Flask API (for Web UI or integrations)
```bash
# Terminal 1: Start server
python app.py

# Terminal 2: Test it
python test_server.py

# Terminal 2: Scan submissions folder
python scan_folder.py
```

---

## How to (Re)Compile the DLL

### Windows (MinGW / MSYS2)
```bash
g++ -shared -fPIC -O2 suffix_automaton.cpp -o suffix_automaton.dll
```

### Linux / Mac
```bash
g++ -shared -fPIC -O2 suffix_automaton.cpp -o libsuffix_automaton.so
```
*(The wrapper auto-detects which extension to load.)*

---

## Install Python Dependencies

```bash
pip install flask flask-cors requests
```

---

## How the Algorithm Works

1. **Build** a Suffix Automaton from File A in O(n) time and space.
2. **Walk** File B through the automaton, tracking the longest match at each position.
3. **Similarity** = (LCS length / average file length) × 100

**Why Suffix Automaton?**
- Naive LCS: O(n × m) time — too slow for many files
- Suffix Automaton: O(n + m) — linear time, scales to 100+ files

---

## Sample Output

```
═══════════════════════════════════════════════════════════════════
        CODEMATCH — Code Plagiarism Detector
═══════════════════════════════════════════════════════════════════
  Folder    : /path/to/CodeMatch/submissions
  Threshold : 60.0%

  Loading submissions...
  ✓ Loaded 3 files: student1.cpp, student2.cpp, student3.cpp

  Running comparisons...
  [██████████████████████░░░░░░░░] 3/3  student2.cpp ↔ student3.cpp

═════════════════════════════════════════════════════════════════
       CODEMATCH — PLAGIARISM DETECTION REPORT
═════════════════════════════════════════════════════════════════
  Threshold: 60.0%  |  Scanned: 3 files  |  Pairs: 3  |  Time: 0.01s

  🚨 SUSPICIOUS PAIRS  (similarity ≥ 60%)
  ─────────────────────────────────────────────────────────────
  #    File A                 File B                 Sim %  Severity
  ─────────────────────────────────────────────────────────────
  1    student1.cpp           student2.cpp           78.5%  ⚠  HIGH

  ✓  CLEAN PAIRS  (similarity < 60%)
  ─────────────────────────────────────────────────────────────
       student1.cpp           student3.cpp           11.2%
       student2.cpp           student3.cpp           14.8%
  ─────────────────────────────────────────────────────────────

  SUMMARY:  1 flagged  /  2 clean  /  3 total pairs

  📄 Report saved → /path/to/CodeMatch/plagiarism_report.txt
```
