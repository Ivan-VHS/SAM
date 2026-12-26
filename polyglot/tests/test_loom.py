import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import loom

class LoomTests(unittest.TestCase):
    def test_split_mixed_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); src=root/"mix.loom"
            src.write_text('%%module id=py lang=python file=src/a.py run="python {file}"\nprint("py")\n%%end\n%%module id=js lang=javascript file=src/b.mjs run="node {file}"\nconsole.log("js")\n%%end\n',encoding="utf-8")
            out=root/"generated"; path=loom.split_source(src,out)
            m=json.loads(path.read_text())
            self.assertEqual([x["id"] for x in m["modules"]],["py","js"])
            self.assertTrue((out/"src/a.py").is_file())
            self.assertTrue((out/"src/b.mjs").is_file())
    def test_reject_path_traversal(self):
        with tempfile.TemporaryDirectory() as temp:
            src=Path(temp)/"bad.loom"
            src.write_text('%%module id=bad lang=python file=../outside.py run="python {file}"\nprint("no")\n%%end\n',encoding="utf-8")
            with self.assertRaises(loom.LoomError): loom.split_source(src,Path(temp)/"out")
    def test_reject_cycle(self):
        m={"schema":loom.SCHEMA,"tasks":[{"id":"a","command":["true"],"depends_on":["b"]},{"id":"b","command":["true"],"depends_on":["a"]}]}
        with self.assertRaises(loom.LoomError): loom.validate(m)
    def test_dependency_graph(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); marker=root/"ready"
            m={"schema":loom.SCHEMA,"root":".","max_parallel":2,"tasks":[
                {"id":"prepare","phase":"build","command":[sys.executable,"-c",f"from pathlib import Path; Path({str(marker)!r}).write_text('yes')"]},
                {"id":"consume","phase":"run","depends_on":["prepare"],"command":[sys.executable,"-c",f"from pathlib import Path; assert Path({str(marker)!r}).read_text() == 'yes'"]}]}
            path=root/"loom.json"; path.write_text(json.dumps(m))
            self.assertEqual(loom.run_manifest(path,"run",2),0)
if __name__=="__main__": unittest.main()
