import asyncio
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from runner import Cell, LoomError, parse_source, run_cells


class LoomParserTests(unittest.TestCase):
    def test_parses_mixed_cells_and_dependencies(self):
        source = '''%%loom 1
%%cell id=core language=python mode=run
print("core")
%%end
%%cell id=ui language=typescript needs=core mode=build
const ready: boolean = true;
%%end
'''
        cells = parse_source(source)
        self.assertEqual([cell.language for cell in cells], ["python", "typescript"])
        self.assertEqual(cells[1].needs, ("core",))

    def test_rejects_missing_dependency(self):
        source = '''%%loom 1
%%cell id=app language=python needs=missing
print("x")
%%end
'''
        with self.assertRaisesRegex(LoomError, "unknown dependencies"):
            parse_source(source)

    def test_rejects_cycle(self):
        source = '''%%loom 1
%%cell id=a language=python needs=b
print("a")
%%end
%%cell id=b language=javascript needs=a
console.log("b")
%%end
'''
        with self.assertRaisesRegex(LoomError, "cycle"):
            parse_source(source)

    def test_rejects_unknown_language(self):
        source = '''%%loom 1
%%cell id=app language=madeup
print("x")
%%end
'''
        with self.assertRaisesRegex(LoomError, "unsupported language"):
            parse_source(source)

    def test_rejects_unterminated_cell(self):
        source = '''%%loom 1
%%cell id=app language=python
print("x")
'''
        with self.assertRaisesRegex(LoomError, "missing %%end"):
            parse_source(source)

    def test_independent_python_cells_run_in_parallel(self):
        cells = [
            Cell("left", "python", "run", (), "import time; time.sleep(0.4); print('LEFT')\n"),
            Cell("right", "python", "run", (), "import time; time.sleep(0.4); print('RIGHT')\n"),
        ]
        with tempfile.TemporaryDirectory() as serial_dir, tempfile.TemporaryDirectory() as parallel_dir:
            started = time.monotonic()
            asyncio.run(run_cells(cells, Path(serial_dir), jobs=1))
            serial_elapsed = time.monotonic() - started
            started = time.monotonic()
            results = asyncio.run(run_cells(cells, Path(parallel_dir), jobs=2))
            parallel_elapsed = time.monotonic() - started
        self.assertEqual([result["status"] for result in results], ["passed", "passed"])
        self.assertLess(
            parallel_elapsed, serial_elapsed * 0.75,
            f"parallel mode did not improve elapsed time: serial={serial_elapsed:.3f}s, parallel={parallel_elapsed:.3f}s",
        )


if __name__ == "__main__":
    unittest.main()
