from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from runtime import PolyWeaveError, parse_source, run_project, topological_layers  # noqa: E402


class PolyWeaveTests(unittest.TestCase):
    def test_parse_mixed_source_and_parallel_layers(self) -> None:
        source = """#!polyweave/v1
@module producer python
print('producer')
@end
@module independent bash
echo independent
@end
@module consumer c11 after=producer
int main(void) { return 0; }
@end
"""
        modules = parse_source(source)
        self.assertEqual([item["id"] for item in modules], ["producer", "independent", "consumer"])
        self.assertEqual(topological_layers(modules), [["independent", "producer"], ["consumer"]])

    def test_reject_dependency_cycle(self) -> None:
        source = """#!polyweave/v1
@module alpha python after=beta
print('a')
@end
@module beta python after=alpha
print('b')
@end
"""
        with self.assertRaisesRegex(PolyWeaveError, "cycle"):
            parse_source(source)

    def test_reject_unknown_dependency(self) -> None:
        source = """#!polyweave/v1
@module alpha python after=missing
print('a')
@end
"""
        with self.assertRaisesRegex(PolyWeaveError, "invalid dependency"):
            parse_source(source)

    def test_run_and_pass_artifact_between_modules(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "polyweave").mkdir()
            project = {
                "schema": "vhs.polyweave.project.v1",
                "execution": {"max_parallel": 2, "output_dir": "build/polyweave"},
                "adapters": {
                    "python": {"extension": ".py", "probe": [sys.executable, "--version"], "run": [sys.executable, "{source}"]}
                }
            }
            project_path = root / "polyweave" / "project.json"
            project_path.write_text(json.dumps(project), encoding="utf-8")
            source_path = root / "case.pwx"
            source_path.write_text("""#!polyweave/v1
@module producer python
import os
from pathlib import Path
Path(os.environ['POLYWEAVE_OUTPUT_DIR'], 'value.txt').write_text('42', encoding='utf-8')
@end
@module consumer python after=producer
import os
from pathlib import Path
value = Path(os.environ['POLYWEAVE_DEPENDENCY_PRODUCER'], 'value.txt').read_text(encoding='utf-8')
assert value == '42'
Path(os.environ['POLYWEAVE_OUTPUT_DIR'], 'result.txt').write_text(value, encoding='utf-8')
@end
""", encoding="utf-8")
            self.assertEqual(run_project(project_path, source_path, jobs=2), 0)
            result = root / "build/polyweave/modules/consumer/result.txt"
            self.assertEqual(result.read_text(encoding="utf-8"), "42")


if __name__ == "__main__":
    unittest.main()
