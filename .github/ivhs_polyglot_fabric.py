#!/usr/bin/env python3
"""IVHS Polyglot Runtime Fabric: discover source languages and run isolated canaries."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".git", ".github", ".forgejo", ".venv", "venv", "__pycache__", ".tox",
        "node_modules", "vendor", "third_party", "build", "dist", "out", "target",
        "coverage", "_deps", "archive", "archives", "backup", "backups"}
EXT = {
    ".py": "python", ".pyi": "python",
    ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".tsx": "typescript",
    ".c": "c", ".h": "c", ".cc": "cpp", ".cpp": "cpp", ".cxx": "cpp",
    ".hh": "cpp", ".hpp": "cpp", ".hxx": "cpp",
    ".rpr": "reaper", ".go": "go", ".rs": "rust", ".java": "java", ".cs": "csharp",
    ".rb": "ruby", ".php": "php", ".swift": "swift",
    ".sh": "shell", ".bash": "shell",
}
MANIFEST = {
    "pyproject.toml": "python", "requirements.txt": "python", "setup.py": "python",
    "package.json": "javascript", "tsconfig.json": "typescript",
    "Cargo.toml": "rust", "go.mod": "go", "pom.xml": "java",
    "Package.swift": "swift", "Gemfile": "ruby", "composer.json": "php",
}
UNHANDLED_EXT = {
    ".ka": "KA/Reaper (.ka)", ".kt": "Kotlin (.kt)",
    ".kts": "Kotlin DSL (.kts)", ".ps1": "PowerShell (.ps1)", ".lua": "Lua (.lua)",
    ".pl": "Perl (.pl)", ".r": "R (.r)", ".dart": "Dart (.dart)",
    ".ex": "Elixir (.ex)", ".exs": "Elixir (.exs)", ".erl": "Erlang (.erl)",
    ".hs": "Haskell (.hs)", ".ml": "OCaml (.ml)", ".zig": "Zig (.zig)",
    ".jl": "Julia (.jl)", ".asm": "Assembly (.asm)", ".s": "Assembly (.s)",
}
RUNNER = {"swift": "macos-latest", "reaper": "ubuntu-latest"}


def discover():
    found, pending = set(), set()
    for current, dirs, files in os.walk(ROOT):
        dirs[:] = [name for name in dirs if name not in SKIP]
        for name in files:
            suffix = Path(name).suffix.lower()
            if suffix in EXT:
                found.add(EXT[suffix])
            if suffix in UNHANDLED_EXT:
                pending.add(UNHANDLED_EXT[suffix])
            if name in MANIFEST:
                found.add(MANIFEST[name])
    lanes = [{"language": name, "runner": RUNNER.get(name, "ubuntu-latest")}
             for name in sorted(found)]
    return {"include": lanes, "unhandled": sorted(pending)}


def run(cmd, cwd, marker=None):
    print("+ " + " ".join(cmd), flush=True)
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode:
        raise RuntimeError("command failed: " + " ".join(cmd))
    if marker and marker not in result.stdout:
        raise RuntimeError("runtime marker missing: " + marker)


def smoke(language):
    marker = "IVHS_POLYGLOT_RUNTIME_OK:" + language
    with tempfile.TemporaryDirectory(prefix="ivhs-polyglot-") as folder:
        work = Path(folder)
        if language == "reaper":
            runtime_root = ROOT if (ROOT / "vhs" / "tests" / "language_capabilities.rpr").is_file() else ROOT / "_deps" / "Reaper"
            fixture = Path("vhs") / "tests" / "language_capabilities.rpr"
            if not (runtime_root / fixture).is_file():
                raise RuntimeError("Reaper smoke fixture was not found: " + str(runtime_root / fixture))
            run([sys.executable, "-m", "reaper", "--check", str(fixture)], runtime_root)
            run([sys.executable, "-m", "reaper", str(fixture)], runtime_root, "VHS_LANGUAGE_CAPABILITY_FABRIC_OK")
        elif language == "python":
            (work / "main.py").write_text('print("' + marker + '")\n')
            run([sys.executable, "main.py"], work, marker)
        elif language == "javascript":
            (work / "main.js").write_text('console.log("' + marker + '");\n')
            run(["node", "main.js"], work, marker)
        elif language == "typescript":
            (work / "main.ts").write_text('const signal: string = "' + marker + '"; console.log(signal);\n')
            run(["npx", "--yes", "--package", "typescript", "tsc", "--strict",
                 "--target", "ES2022", "--module", "commonjs", "--outDir", "out", "main.ts"], work)
            run(["node", "out/main.js"], work, marker)
        elif language == "c":
            (work / "main.c").write_text('#include <stdio.h>\nint main(void) { puts("' + marker + '"); return 0; }\n')
            run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "main.c", "-o", "smoke"], work)
            run([str(work / "smoke")], work, marker)
        elif language == "cpp":
            (work / "main.cpp").write_text('#include <iostream>\nint main() { std::cout << "' + marker + '" << std::endl; }\n')
            run(["c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "main.cpp", "-o", "smoke"], work)
            run([str(work / "smoke")], work, marker)
        elif language == "go":
            (work / "go.mod").write_text("module ivhs-polyglot-smoke\n\ngo 1.22\n")
            (work / "main.go").write_text('package main\nimport "fmt"\nfunc main() { fmt.Println("' + marker + '") }\n')
            run(["go", "run", "."], work, marker)
        elif language == "rust":
            (work / "main.rs").write_text('fn main() { println!("' + marker + '"); }\n')
            run(["rustc", "--edition=2021", "main.rs", "-o", "smoke"], work)
            run([str(work / "smoke")], work, marker)
        elif language == "java":
            (work / "Main.java").write_text('public class Main { public static void main(String[] a) { System.out.println("' + marker + '"); } }\n')
            run(["javac", "Main.java"], work)
            run(["java", "-cp", str(work), "Main"], work, marker)
        elif language == "csharp":
            (work / "Smoke.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup></Project>\n')
            (work / "Program.cs").write_text('Console.WriteLine("' + marker + '");\n')
            run(["dotnet", "run", "--project", str(work / "Smoke.csproj"), "--configuration", "Release"], work, marker)
        elif language == "ruby":
            (work / "main.rb").write_text('puts "' + marker + '"\n')
            run(["ruby", "main.rb"], work, marker)
        elif language == "php":
            (work / "main.php").write_text('<?php echo "' + marker + '\\n";\n')
            run(["php", "main.php"], work, marker)
        elif language == "swift":
            (work / "main.swift").write_text('print("' + marker + '")\n')
            run(["swiftc", "main.swift", "-o", "smoke"], work)
            run([str(work / "smoke")], work, marker)
        elif language == "shell":
            (work / "main.sh").write_text('set -euo pipefail\nprintf "%s\\n" "' + marker + '"\n')
            run(["bash", "main.sh"], work, marker)
        else:
            raise ValueError("no adapter for " + language)


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "discover":
        print(json.dumps(discover(), separators=(",", ":")))
        return 0
    if len(sys.argv) == 3 and sys.argv[1] == "smoke":
        smoke(sys.argv[2])
        return 0
    print("usage: ivhs_polyglot_fabric.py discover|smoke LANGUAGE", file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print("POLYGLOT_FABRIC_ERROR: " + str(error), file=sys.stderr)
        raise SystemExit(1)
