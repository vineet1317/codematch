# 🔍 CodeMatch — Code Plagiarism Detector

![Language](https://img.shields.io/badge/Core-C%2B%2B-blue?style=flat-square)
![Python](https://img.shields.io/badge/API-Python%20%2F%20Flask-yellow?style=flat-square)
![Algorithm](https://img.shields.io/badge/Algorithm-Suffix%20Automaton-orange?style=flat-square)
![Complexity](https://img.shields.io/badge/Complexity-O(n%2Bm)-green?style=flat-square)
![Platform](https://img.shields.io/badge/Platform-Windows%20%2F%20Linux-lightgrey?style=flat-square)

A high-performance code plagiarism detection tool built on a **Suffix Automaton** — a data structure that finds the Longest Common Substring between two files in **O(n + m) linear time**, making it dramatically faster than brute-force approaches.

Point it at a folder of student `.cpp` submissions, and it tells you exactly which pairs are suspicious and by how much.

---

## 📸 Sample Output

```
════════════════════════════════════════════════════════════════
             CODEMATCH — PLAGIARISM DETECTION REPORT
════════════════════════════════════════════════════════════════
  Files Scanned : 3     Threshold : 60%     Time : 0.02s

  🚨 SUSPICIOUS PAIRS
  ────────────────────────────────────────────────────────────
  #    File A            File B            Similarity  Level
  ────────────────────────────────────────────────────────────
  1    student1.cpp      student2.cpp        78.5%    ⚠ HIGH
  ────────────────────────────────────────────────────────────

  ✓ CLEAN PAIRS
  ────────────────────────────────────────────────────────────
       student1.cpp      student3.cpp        11.2%
       student2.cpp      student3.cpp        14.8%
  ────────────────────────────────────────────────────────────

  SUMMARY:  1 flagged  /  2 clean  /  3 total pairs
  📄 Report saved → plagiarism_report.txt
```

---

## ⚡ Quick Start

**Step 1 — Install Python dependencies**
```bash
pip install flask flask-cors requests
```

**Step 2 — Put your `.cpp` files in the `submissions/` folder**
```
submissions/
├── alice.cpp
├── bob.cpp
└── charlie.cpp
```

**Step 3 — Run**
```bash
python plagiarism_check.py
```

That's it. No server. No setup. Results print to terminal and save to `plagiarism_report.txt`.

---

## 🗂️ Project Structure

```
codematch/
│
├── suffix_automaton.cpp     ← C++ core engine (the algorithm lives here)
├── suffix_automaton.h       ← Header file
├── suffix_automaton.dll     ← Pre-compiled binary for Windows
│
├── sa_wrapper.py            ← Bridges Python ↔ C++ via ctypes
├── plagiarism_check.py      ← ⭐ Main script — run this
│
├── app.py                   ← Flask REST API (for web/frontend integration)
├── scan_folder.py           ← Alternative: sends files to the API
│
└── submissions/             ← Drop student .cpp files here
    ├── student1.cpp         (sample)
    ├── student2.cpp         (sample)
    └── student3.cpp         (sample)
```

---

## 🧠 How It Works

### The Core Idea

Plagiarism detection is fundamentally a **string matching problem**: given two pieces of code, how much do they share?

This project solves it using a **Suffix Automaton** — a compact state machine that represents all substrings of a string simultaneously.

### Step-by-Step

```
File A  ──► Build Suffix Automaton  ──► Compact state machine in O(n)
                                              │
File B  ──► Walk through the automaton ──► Track longest match at each step
                                              │
                                         LCS Length
                                              │
                          Similarity % = (LCS / avg length) × 100
```

### Why Not Just Use a Naive Approach?

| Method | Time Complexity | For 2 files of 1000 chars |
|---|---|---|
| Brute-force (check every pair) | O(n² × m) | ~1,000,000 operations |
| Dynamic Programming LCS | O(n × m) | ~1,000,000 operations |
| **Suffix Automaton (this project)** | **O(n + m)** | **~2,000 operations** |

The Suffix Automaton is **500× faster** for typical code files.

### Code Preprocessing Pipeline

Before comparing, every file goes through a sanitizer:
1. Remove `//` single-line comments
2. Remove `/* */` multi-line comments
3. Strip all non-alphabetical characters (operators, semicolons, brackets)
4. Lowercase everything

This means minor edits like renaming variables or adding comments will not significantly affect detection.

---

## 🔧 Usage Options

### Option A — Standalone (No server needed)
```bash
# Default: scans ./submissions, threshold 60%
python plagiarism_check.py

# Custom folder
python plagiarism_check.py --folder my_class_submissions

# Custom threshold (raise it to reduce false positives)
python plagiarism_check.py --threshold 75

# Save report to a specific file
python plagiarism_check.py --out report_cs101_jan.txt

# All options together
python plagiarism_check.py --folder submissions --threshold 70 --out report.txt
```

### Option B — Flask API (for web integration)
```bash
# Terminal 1: start the API server
python app.py

# Terminal 2: scan the submissions folder via API
python scan_folder.py

# Or call the API directly:
# POST http://localhost:5000/api/compare       → compare two files
# POST http://localhost:5000/api/batch-compare → compare N files
```

---

## 🔨 Compile the C++ Engine Yourself

The `.dll` is pre-built for Windows. To rebuild or compile for Linux/Mac:

**Windows (MinGW)**
```bash
g++ -shared -fPIC -O2 suffix_automaton.cpp -o suffix_automaton.dll
```

**Linux / Mac**
```bash
g++ -shared -fPIC -O2 suffix_automaton.cpp -o libsuffix_automaton.so
```

The Python wrapper auto-detects which file to load.

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Core Engine | C++ | Suffix Automaton, LCS computation |
| Bridge | Python `ctypes` | Calls C++ functions from Python |
| API | Flask + Flask-CORS | REST endpoints for web use |
| Preprocessing | Python `re` | Code sanitization |
| Interface | CLI / REST API | Two usage modes |

---

## ⚠️ Known Limitation

This tool detects **token-level similarity** — matching sequences of characters after stripping code symbols. It will catch copy-pasted code with minor edits, reordered lines, and comment changes. It will not catch two students who independently wrote the same algorithm with completely different variable names and structure — that requires AST-based comparison, which is a planned future enhancement.

---

## 📋 Requirements

- Python 3.10+
- g++ (MinGW on Windows, or GCC on Linux) — only needed if recompiling
- `pip install flask flask-cors requests`
