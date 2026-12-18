#!/usr/bin/env python3
"""Run the proposed test_guard.py against the proposed dabba_guard.py, before either is installed.

    python3 -B proposals/2026-12-18-approved-edits/run_tests.py

Both files sit in this folder, so the test's path to the guard and the guard's project root are pointed at
this folder and the project root. Nothing under .claude/ is read for code or written.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
src = (HERE / "test_guard.py").read_text(encoding="utf-8")
src = src.replace('GUARD = Path(__file__).resolve().parents[2] / "hooks" / "dabba_guard.py"',
                  f'GUARD = Path({str(HERE / "dabba_guard.py")!r})')
src = src.replace("spec.loader.exec_module(g)\n",
                  f"spec.loader.exec_module(g)\ng.HARNESS_ROOT = Path({str(PROJECT)!r})\n")
assert "g.HARNESS_ROOT = Path(" in src and str(HERE) in src, "test_guard.py layout changed; update run_tests.py"
ns = {"__name__": "proposed_test_guard", "__file__": str(HERE / "test_guard.py")}
exec(compile(src, str(HERE / "test_guard.py"), "exec"), ns)

import unittest  # noqa: E402

suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(obj) for obj in ns.values()
                           if isinstance(obj, type) and issubclass(obj, unittest.TestCase) and obj is not unittest.TestCase)
result = unittest.TextTestRunner(verbosity=1).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
