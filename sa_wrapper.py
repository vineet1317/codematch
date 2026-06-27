import ctypes
import os
import sys

# ─────────────────────────────────────────────────────────────
#  Smart DLL Loader — tries multiple locations automatically
# ─────────────────────────────────────────────────────────────
def _load_library():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    dll_name   = "suffix_automaton.dll"  # Windows
    so_name    = "libsuffix_automaton.so"  # Linux/Mac

    # Search order: same folder → core/ subfolder → ../core/
    candidates = [
        os.path.join(script_dir, dll_name),
        os.path.join(script_dir, so_name),
        os.path.join(script_dir, "core", dll_name),
        os.path.join(script_dir, "core", so_name),
        os.path.join(script_dir, "..", "core", dll_name),
        os.path.join(script_dir, "..", "core", so_name),
    ]

    for path in candidates:
        if os.path.exists(path):
            try:
                lib = ctypes.CDLL(path)
                print(f"[SA] Loaded engine from: {os.path.abspath(path)}")
                return lib
            except OSError as e:
                continue  # try next candidate

    # ── Nothing found: show a clear fix guide ──────────────────
    print("\n[ERROR] suffix_automaton DLL/SO not found.")
    print("Tried these locations:")
    for p in candidates:
        print(f"  {os.path.abspath(p)}")
    print("\nFix: Put suffix_automaton.dll in the SAME folder as sa_wrapper.py")
    print("  OR compile fresh on Linux:  g++ -shared -fPIC -O2 suffix_automaton.cpp -o libsuffix_automaton.so")
    sys.exit(1)

# ─────────────────────────────────────────────────────────────
#  Wire up function signatures
# ─────────────────────────────────────────────────────────────
_lib = _load_library()

_lib.SA_new.argtypes  = []
_lib.SA_new.restype   = ctypes.c_void_p

_lib.SA_delete.argtypes = [ctypes.c_void_p]
_lib.SA_delete.restype  = None

_lib.SA_compare.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
_lib.SA_compare.restype  = ctypes.c_double

_lib.SA_findLCS.argtypes = [ctypes.c_void_p, ctypes.c_char_p,
                             ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
_lib.SA_findLCS.restype  = ctypes.c_int

# ─────────────────────────────────────────────────────────────
#  Public Python class
# ─────────────────────────────────────────────────────────────
class SuffixAutomaton:
    """
    Thin wrapper around the C++ Suffix Automaton engine.

    Usage:
        sa = SuffixAutomaton()
        pct = sa.compare("hello", "helloworld")   # → float (0-100)
        length, text = sa.find_lcs("hello", "helloworld")
    """
    MAX_INPUT = 100_000  # Safety guard matching C++ MAXN

    def __init__(self):
        self.obj = _lib.SA_new()
        if not self.obj:
            raise RuntimeError("Failed to create SuffixAutomaton object in C++")

    def __del__(self):
        if hasattr(self, "obj") and self.obj:
            _lib.SA_delete(self.obj)

    def _guard(self, s: str, label: str) -> str:
        """Truncate and validate input before handing to C++."""
        if len(s) > self.MAX_INPUT:
            print(f"[SA] Warning: {label} truncated from {len(s)} to {self.MAX_INPUT} chars")
            s = s[:self.MAX_INPUT]
        return s

    def compare(self, s1: str, s2: str) -> float:
        """Return similarity percentage (0.0 – 100.0)."""
        s1 = self._guard(s1, "string1")
        s2 = self._guard(s2, "string2")
        if not s1 or not s2:
            return 0.0
        return _lib.SA_compare(self.obj, s1.encode("utf-8"), s2.encode("utf-8"))

    def find_lcs(self, s1: str, s2: str) -> tuple[int, str]:
        """Return (length, text) of the Longest Common Substring."""
        s1 = self._guard(s1, "string1")
        s2 = self._guard(s2, "string2")
        if not s1 or not s2:
            return 0, ""
        buf = ctypes.create_string_buffer(10_000)
        length = _lib.SA_findLCS(self.obj, s1.encode("utf-8"),
                                  s2.encode("utf-8"), buf, 10_000)
        return length, buf.value.decode("utf-8")
