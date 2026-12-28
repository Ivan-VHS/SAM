#!/usr/bin/env python3
"""Portable project and multimedia foundation for the Ivan-VHS repository fleet.

Standard-library only. Media decoding is intentionally honest: PCM WAV is built in;
other codecs/containers are probed and require an explicitly installed backend.
No remote telemetry or destructive refactoring is performed by default.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import platform as host_platform
import re
import shutil
import struct
import sys
import time
import wave
from collections import Counter, defaultdict, deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Deque, Dict, Iterable, List, Optional, Sequence, Tuple

VERSION = "1.0.0"
PROFILE_SCHEMA = "ecosystem-foundation.profile.v1"
DEFAULT_EXCLUDES = {
    ".git", ".hg", ".svn", ".idea", ".vs", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", "node_modules", "target", "build", "dist",
    "out", "vendor", ".venv", "venv", "coverage", "site-packages"
}
LANGUAGE_BY_SUFFIX = {
    ".c": "C", ".h": "C/C headers", ".cc": "C++", ".cpp": "C++", ".cxx": "C++",
    ".hpp": "C++ headers", ".cs": "C#", ".rs": "Rust", ".py": "Python",
    ".rpr": "Reaper", ".js": "JavaScript", ".jsx": "JavaScript/JSX",
    ".ts": "TypeScript", ".tsx": "TypeScript/TSX", ".go": "Go", ".java": "Java",
    ".kt": "Kotlin", ".swift": "Swift", ".m": "Objective-C", ".mm": "Objective-C++",
    ".sh": "Shell", ".ps1": "PowerShell", ".bat": "Batch", ".cmd": "Batch",
    ".json": "JSON", ".toml": "TOML", ".yaml": "YAML", ".yml": "YAML",
    ".md": "Markdown", ".xml": "XML", ".html": "HTML", ".css": "CSS",
    ".sql": "SQL", ".lua": "Lua", ".php": "PHP", ".rb": "Ruby", ".pl": "Perl"
}
BUILD_MARKERS = {
    "CMake": ["CMakeLists.txt", "CMakePresets.json"],
    "Make": ["Makefile", "makefile"],
    "Python": ["pyproject.toml", "setup.py", "requirements.txt"],
    "Cargo": ["Cargo.toml"], ".NET": ["*.sln", "*.csproj"],
    "Node": ["package.json"], "Reaper": ["*.rpr"], "Meson": ["meson.build"],
    "Go": ["go.mod"], "Java": ["pom.xml", "build.gradle", "build.gradle.kts"]
}
MAGIC_FORMATS = [
    (b"fLaC", "flac", "audio"), (b"OggS", "ogg", "audio/container"),
    (b"\x1aE\xdf\xa3", "matroska/webm", "audio-video/container"),
    (b"\x89PNG\r\n\x1a\n", "png", "image"), (b"GIF87a", "gif", "image"),
    (b"GIF89a", "gif", "image"), (b"RIFF", "riff", "container"),
    (b"ID3", "mp3", "audio"), (b"\xff\xd8\xff", "jpeg", "image")
]
SECRET_KEY = re.compile(r"(token|secret|password|passwd|authorization|api[_-]?key|private[_-]?key|cookie)", re.I)
SECRET_VALUE = re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/-]+=*|\b(?:gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,})\b")


class FoundationError(Exception):
    """Expected, user-correctable foundation error."""


def load_profile(path: Path) -> Dict[str, Any]:
    try:
        profile = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise FoundationError(f"Profile not found: {path}") from exc
    except (OSError, json.JSONDecodeError) as exc:
        raise FoundationError(f"Cannot read profile {path}: {exc}") from exc
    if profile.get("schema") != PROFILE_SCHEMA:
        raise FoundationError(f"Unsupported profile schema; expected {PROFILE_SCHEMA}")
    if not isinstance(profile.get("repository"), dict) or not profile["repository"].get("name"):
        raise FoundationError("Profile must define repository.name")
    if not isinstance(profile.get("subsystems", []), list):
        raise FoundationError("Profile subsystems must be a list")
    return profile


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (OSError, ValueError):
        return False


def host_info() -> Dict[str, Any]:
    system = host_platform.system().lower()
    return {
        "system": system,
        "release": host_platform.release(),
        "machine": host_platform.machine().lower(),
        "python": host_platform.python_version(),
        "byteorder": sys.byteorder,
        "path_separator": os.sep,
        "capabilities": {
            "filesystem": True,
            "threads": True,
            "process_spawn": hasattr(os, "spawnv"),
            "windows_device_api": system == "windows",
            "posix_device_api": system in {"linux", "darwin", "freebsd"},
            "audio_device_backend": False,
            "video_device_backend": False
        }
    }


def analyze_project(root: Path, profile: Dict[str, Any], max_files: int = 30000,
                    max_file_bytes: int = 8 * 1024 * 1024) -> Dict[str, Any]:
    root = root.resolve()
    if not root.is_dir():
        raise FoundationError(f"Project root is not a directory: {root}")
    ignore = set(DEFAULT_EXCLUDES) | set(profile.get("analysis", {}).get("exclude_dirs", []))
    files: List[Path] = []
    dirs = 0
    total_bytes = 0
    errors: List[str] = []
    for current, dirnames, filenames in os.walk(root, followlinks=False):
        current_path = Path(current)
        dirnames[:] = sorted(d for d in dirnames if d not in ignore and not (current_path / d).is_symlink())
        dirs += len(dirnames)
        for filename in sorted(filenames):
            candidate = current_path / filename
            if candidate.is_symlink() or not _inside(candidate, root):
                continue
            try:
                size = candidate.stat().st_size
            except OSError as exc:
                errors.append(f"stat:{candidate.relative_to(root)}:{exc.__class__.__name__}")
                continue
            if size > max_file_bytes:
                continue
            files.append(candidate)
            total_bytes += size
            if len(files) >= max_files:
                errors.append(f"file_limit_reached:{max_files}")
                break
        if len(files) >= max_files:
            break

    languages: Counter[str] = Counter()
    relative_paths = {p.relative_to(root).as_posix() for p in files}
    for path in files:
        language = LANGUAGE_BY_SUFFIX.get(path.suffix.lower())
        if language:
            languages[language] += 1

    build_systems: List[str] = []
    for label, markers in BUILD_MARKERS.items():
        if any(any(Path(path).match(marker) for path in relative_paths) for marker in markers):
            build_systems.append(label)

    tests = [p for p in relative_paths if "/test" in p.lower() or p.lower().startswith("test") or "/tests/" in p.lower()]
    workflows = [p for p in relative_paths if p.startswith(".github/workflows/")]
    docs = [p for p in relative_paths if p.lower().endswith((".md", ".rst", ".adoc"))]
    media_exts = {".wav", ".flac", ".mp3", ".ogg", ".opus", ".aac", ".m4a", ".mp4", ".mkv", ".webm", ".mov", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".srt", ".vtt"}
    media_files = [p for p in relative_paths if Path(p).suffix.lower() in media_exts]

    declared = profile.get("subsystems", [])
    present = []
    missing = []
    for subsystem in declared:
        path_hint = subsystem.get("path")
        item = {"id": subsystem.get("id"), "title": subsystem.get("title"), "domain": subsystem.get("domain"), "path": path_hint}
        if not path_hint or path_hint in relative_paths or any(p.startswith(path_hint.rstrip("/") + "/") for p in relative_paths):
            present.append(item)
        else:
            missing.append(item)

    return {
        "schema": "ecosystem-foundation.analysis.v1",
        "tool_version": VERSION,
        "repository": profile["repository"],
        "root": str(root),
        "inventory": {
            "files_scanned": len(files), "directories_seen": dirs,
            "known_file_bytes": total_bytes, "known_file_mib": round(total_bytes / (1024 * 1024), 3),
            "languages": dict(languages.most_common()), "build_systems": sorted(build_systems),
            "test_paths": len(tests), "workflow_files": len(workflows),
            "documentation_files": len(docs), "media_assets": len(media_files)
        },
        "declared_subsystems": {"present_or_virtual": present, "path_not_found": missing},
        "ownership": profile.get("ownership", {}),
        "main_functions": profile.get("main_functions", []),
        "verification": profile.get("verification", {}),
        "media_scope": profile.get("media", {}),
        "cross_platform": profile.get("cross_platform", {}),
        "analysis_limits": {"max_files": max_files, "max_file_bytes": max_file_bytes, "symlinks_followed": False},
        "warnings": errors
    }


@dataclass(frozen=True)
class MediaProbe:
    path: str
    format: str
    category: str
    size_bytes: int
    status: str
    details: Dict[str, Any]


def probe_media(path: Path) -> MediaProbe:
    path = path.resolve()
    if not path.is_file():
        raise FoundationError(f"Media file not found: {path}")
    size = path.stat().st_size
    if size <= 0:
        raise FoundationError("Media file is empty")
    with path.open("rb") as stream:
        head = stream.read(64)
    ext = path.suffix.lower()
    if head.startswith(b"RIFF") and head[8:12] == b"WAVE":
        try:
            with wave.open(str(path), "rb") as wav:
                params = {
                    "channels": wav.getnchannels(), "sample_rate": wav.getframerate(),
                    "sample_width_bytes": wav.getsampwidth(), "frames": wav.getnframes(),
                    "compression": wav.getcomptype(), "duration_seconds": round(wav.getnframes() / max(1, wav.getframerate()), 6)
                }
                if params["channels"] <= 0 or params["sample_rate"] <= 0 or params["sample_width_bytes"] not in (1, 2, 3, 4):
                    raise FoundationError("WAV format chunk has invalid channel/rate/sample-width values")
            return MediaProbe(str(path), "wav", "audio", size, "header-probed", params)
        except (wave.Error, EOFError) as exc:
            raise FoundationError(f"Invalid WAV header: {exc}") from exc
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return MediaProbe(str(path), "webp", "image", size, "header-probed", {})
    if len(head) >= 12 and head[4:8] == b"ftyp":
        brand = head[8:12].decode("ascii", "replace")
        return MediaProbe(str(path), "iso-bmff", "audio-video/container", size, "container-probed", {"major_brand": brand})
    for magic, fmt, category in MAGIC_FORMATS:
        if head.startswith(magic):
            return MediaProbe(str(path), fmt, category, size, "header-probed", {})
    if head.startswith(b"\x00\x00\x00\x01") or head.startswith(b"\x00\x00\x01"):
        return MediaProbe(str(path), "annex-b", "video/elementary", size, "header-probed", {})
    if ext in {".srt", ".vtt"}:
        return MediaProbe(str(path), ext[1:], "subtitles", size, "extension-probed", {})
    return MediaProbe(str(path), ext.lstrip(".") or "unknown", "unknown", size, "unrecognized", {})


def decode_pcm_wave(path: Path, max_samples: int = 4_000_000) -> Dict[str, Any]:
    """Decode integer PCM WAV into normalized floats, with a strict sample bound."""
    try:
        with wave.open(str(path), "rb") as wav:
            channels, rate = wav.getnchannels(), wav.getframerate()
            width, frames, compression = wav.getsampwidth(), wav.getnframes(), wav.getcomptype()
            if compression != "NONE":
                raise FoundationError(f"Unsupported WAV compression: {compression}")
            if width not in (1, 2, 3, 4):
                raise FoundationError(f"Unsupported PCM sample width: {width} bytes")
            count = frames * channels
            if count > max_samples:
                raise FoundationError(f"Sample limit exceeded: {count} > {max_samples}")
            raw = wav.readframes(frames)
    except (wave.Error, EOFError, OSError) as exc:
        raise FoundationError(f"Cannot decode WAV: {exc}") from exc
    samples: List[float] = []
    if width == 1:
        samples = [(b - 128) / 128.0 for b in raw]
    elif width == 2:
        n = len(raw) // 2
        samples = [v / 32768.0 for v in struct.unpack("<" + "h" * n, raw)]
    elif width == 3:
        for i in range(0, len(raw) - 2, 3):
            value = raw[i] | (raw[i + 1] << 8) | (raw[i + 2] << 16)
            if value & 0x800000:
                value -= 1 << 24
            samples.append(value / 8388608.0)
    else:
        n = len(raw) // 4
        samples = [v / 2147483648.0 for v in struct.unpack("<" + "i" * n, raw)]
    return {"sample_rate": rate, "channels": channels, "frames": frames, "sample_width_bytes": width, "samples": samples}


def encode_pcm16_wave(samples: Sequence[float], path: Path, sample_rate: int, channels: int = 1) -> Path:
    if sample_rate <= 0 or channels <= 0:
        raise FoundationError("sample_rate and channels must be positive")
    if len(samples) % channels:
        raise FoundationError("Sample count must be divisible by channel count")
    if len(samples) > 16_000_000:
        raise FoundationError("Encoding sample limit exceeded (16 million samples)")
    out = bytearray()
    for value in samples:
        numeric = max(-1.0, min(1.0, float(value)))
        integer = int(round(numeric * (32767 if numeric >= 0 else 32768)))
        out.extend(struct.pack("<h", integer))
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(bytes(out))
    return path


def resample_linear(samples: Sequence[float], source_rate: int, target_rate: int,
                    channels: int = 1, max_samples: int = 16_000_000) -> List[float]:
    if min(source_rate, target_rate, channels) <= 0 or len(samples) % channels:
        raise FoundationError("Invalid sample rates, channel count or interleaved sample length")
    source_frames = len(samples) // channels
    if source_frames == 0 or source_rate == target_rate:
        return list(samples)
    target_frames = max(1, int(round(source_frames * target_rate / source_rate)))
    if target_frames * channels > max_samples:
        raise FoundationError("Resampled output exceeds configured sample limit")
    result: List[float] = []
    ratio = source_rate / target_rate
    for frame in range(target_frames):
        position = min(source_frames - 1, frame * ratio)
        left = int(position)
        right = min(source_frames - 1, left + 1)
        fraction = position - left
        for channel in range(channels):
            a = float(samples[left * channels + channel])
            b = float(samples[right * channels + channel])
            result.append(a + (b - a) * fraction)
    return result


class MediaBackendRegistry:
    """Explicit capability registry; unregistered codecs are never treated as available."""
    def __init__(self) -> None:
        self._backends: Dict[str, Dict[str, Any]] = {
            "wav.pcm": {"status": "built-in", "operations": ["probe", "decode", "encode"], "sample_formats": ["u8", "s16le", "s24le", "s32le"], "container": "wav"}
        }

    def register(self, backend_id: str, descriptor: Dict[str, Any]) -> None:
        if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{1,63}", backend_id):
            raise FoundationError("Backend id must be a stable lowercase identifier")
        if backend_id in self._backends:
            raise FoundationError(f"Backend already registered: {backend_id}")
        if not descriptor.get("adapter") or not descriptor.get("operations"):
            raise FoundationError("Backend descriptor requires adapter and operations")
        self._backends[backend_id] = dict(descriptor, status="registered-adapter")

    def list(self) -> Dict[str, Any]:
        return {key: self._backends[key] for key in sorted(self._backends)}

    def require(self, backend_id: str, operation: str) -> Dict[str, Any]:
        backend = self._backends.get(backend_id)
        if not backend or operation not in backend.get("operations", []):
            raise FoundationError(f"Capability unavailable: {backend_id}.{operation}; install/register an explicit host adapter")
        return backend


@dataclass
class MediaPacket:
    stream_id: str
    pts: int
    timebase_num: int
    timebase_den: int
    payload: bytes
    keyframe: bool = False

    @property
    def timestamp_seconds(self) -> float:
        if self.timebase_den <= 0:
            raise FoundationError("Packet timebase denominator must be positive")
        return self.pts * self.timebase_num / self.timebase_den


class PlaybackState:
    STOPPED = "stopped"
    READY = "ready"
    PLAYING = "playing"
    PAUSED = "paused"


class PlaybackSession:
    """Transport/state core; actual device I/O is supplied through a host sink adapter."""
    def __init__(self, sink: Optional[Callable[[bytes, int, int], None]] = None, queue_limit: int = 64) -> None:
        if queue_limit < 1:
            raise FoundationError("queue_limit must be positive")
        self.state = PlaybackState.STOPPED
        self.position_frames = 0
        self.queue: Deque[Tuple[bytes, int, int]] = deque(maxlen=queue_limit)
        self.sink = sink
        self.sample_rate = 0
        self.channels = 0

    def open(self, sample_rate: int, channels: int) -> None:
        if sample_rate <= 0 or channels <= 0:
            raise FoundationError("Invalid playback stream format")
        self.sample_rate, self.channels = sample_rate, channels
        self.position_frames = 0
        self.queue.clear()
        self.state = PlaybackState.READY

    def play(self) -> None:
        if self.state not in {PlaybackState.READY, PlaybackState.PAUSED}:
            raise FoundationError(f"Cannot play from state {self.state}")
        self.state = PlaybackState.PLAYING

    def pause(self) -> None:
        if self.state != PlaybackState.PLAYING:
            raise FoundationError(f"Cannot pause from state {self.state}")
        self.state = PlaybackState.PAUSED

    def enqueue(self, pcm16le: bytes) -> None:
        if self.state not in {PlaybackState.READY, PlaybackState.PLAYING, PlaybackState.PAUSED}:
            raise FoundationError("Playback stream is not open")
        frame_bytes = self.channels * 2
        if len(pcm16le) % frame_bytes:
            raise FoundationError("PCM packet is not aligned to whole frames")
        if len(self.queue) == self.queue.maxlen:
            raise FoundationError("Playback queue is full; apply back-pressure")
        self.queue.append((pcm16le, self.sample_rate, self.channels))

    def drain_one(self) -> bool:
        if self.state != PlaybackState.PLAYING or not self.queue:
            return False
        payload, rate, channels = self.queue.popleft()
        if self.sink:
            self.sink(payload, rate, channels)
        self.position_frames += len(payload) // (channels * 2)
        return True

    def seek_frame(self, frame: int) -> None:
        if frame < 0 or self.state == PlaybackState.STOPPED:
            raise FoundationError("Seek requires an open stream and a non-negative frame")
        self.position_frames = frame
        self.queue.clear()

    def stop(self) -> None:
        self.queue.clear()
        self.position_frames = 0
        self.state = PlaybackState.STOPPED


# A deliberately small alias set makes reports and adapters converge on stable domains.
DOMAIN_ALIASES = {
    "audio-dsp": "audio", "audio-processing": "audio", "sound": "audio",
    "video-editing": "video", "video-rendering": "video", "animation": "motion",
    "sprite-animation": "motion", "asset-validation": "assets", "media-io": "media",
    "codec-runtime": "media", "observability": "telemetry", "logging": "telemetry",
    "project-analysis": "analysis", "code-analysis": "analysis", "refactoring": "improvement"
}


def canonical_domain(value: str) -> str:
    key = re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")
    return DOMAIN_ALIASES.get(key, key)


def consolidation_plan(profile: Dict[str, Any]) -> Dict[str, Any]:
    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for item in profile.get("subsystems", []):
        domain = canonical_domain(item.get("domain", item.get("id", "general")))
        grouped[domain].append(item)
    groups = []
    proposals = []
    for domain, entries in sorted(grouped.items()):
        groups.append({"domain": domain, "members": [x.get("id") for x in entries], "count": len(entries)})
        if len(entries) > 1:
            proposals.append({
                "kind": "unify-contract",
                "domain": domain,
                "members": [x.get("id") for x in entries],
                "action": "Create one canonical interface and keep specialized handlers behind adapters.",
                "requires_review": True
            })
    return {
        "schema": "ecosystem-foundation.consolidation.v1",
        "repository": profile["repository"],
        "subsystem_groups": groups,
        "proposals": proposals,
        "guardrails": [
            "Planning only: no source files are merged or deleted.",
            "Preserve one domain owner; consumers integrate through versioned contracts.",
            "Keep specialized handlers when semantics, security or platform APIs differ.",
            "Every consolidation requires tests and a reversible change set."
        ]
    }


def _redact(value: Any, key: str = "") -> Any:
    if SECRET_KEY.search(key):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): _redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact(v) for v in value[:200]]
    if isinstance(value, str):
        return SECRET_VALUE.sub("[REDACTED]", value)[:1000]
    if isinstance(value, (int, float, bool)) or value is None:
        return value
    return str(value)[:1000]


def record_event(profile: Dict[str, Any], root: Path, event_type: str,
                 details: Optional[Dict[str, Any]] = None) -> bool:
    settings = profile.get("observability", {})
    if not settings.get("enabled", False):
        return False
    if settings.get("mode", "local") != "local":
        raise FoundationError("Only local observability is supported by this foundation")
    log_path = (root / settings.get("file", ".ecosystem-foundation/events.jsonl")).resolve()
    if not _inside(log_path, root.resolve()):
        raise FoundationError("Event log path escapes project root")
    event = {
        "schema": "ecosystem-foundation.event.v1", "timestamp_unix": int(time.time()),
        "repository": profile["repository"].get("name"), "type": str(event_type)[:80],
        "details": _redact(details or {})
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
    return True


def _candidate_improvement(path: Path) -> Optional[str]:
    suffix = path.suffix.lower()
    try:
        original = path.read_text(encoding="utf-8")
    except (UnicodeError, OSError):
        return None
    if suffix == ".json":
        try:
            parsed = json.loads(original)
        except json.JSONDecodeError:
            return None
        improved = json.dumps(parsed, ensure_ascii=False, indent=2) + "\n"
        return improved if improved != original else None
    if suffix in {".md", ".txt", ".toml", ".yaml", ".yml", ".ini", ".cfg"}:
        improved = "\n".join(line.rstrip() for line in original.splitlines())
        if original and not improved.endswith("\n"):
            improved += "\n"
        return improved if improved != original else None
    return None


def formatter_inventory(root: Path) -> List[Dict[str, Any]]:
    """Report native formatter adapters that are installed; never execute them."""
    root = root.resolve()
    candidates = [
        ("ruff", "ruff", [".py"]),
        ("black", "black", [".py"]),
        ("clang-format", "clang-format", [".c", ".h", ".cc", ".cpp", ".cxx", ".hpp"]),
        ("rustfmt", "rustfmt", [".rs"]),
        ("dotnet-format", "dotnet", [".cs"]),
        ("prettier", "prettier", [".js", ".jsx", ".ts", ".tsx", ".json", ".yaml", ".yml", ".md", ".css"])
    ]
    ext_counts: Counter[str] = Counter()
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in DEFAULT_EXCLUDES and not (Path(current) / d).is_symlink()]
        for filename in files:
            ext_counts[Path(filename).suffix.lower()] += 1
    result = []
    for adapter_id, executable, extensions in candidates:
        path = shutil.which(executable)
        matching_files = sum(ext_counts.get(ext, 0) for ext in extensions)
        result.append({
            "id": adapter_id,
            "executable": executable,
            "available": bool(path),
            "executable_path": path,
            "matching_source_files": matching_files,
            "execution": "not-run; invoke the native formatter through a reviewed, repository-specific command"
        })
    return result


def improve_files(root: Path, apply: bool = False, max_files: int = 1000) -> Dict[str, Any]:
    root = root.resolve()
    if not root.is_dir():
        raise FoundationError(f"Project root is not a directory: {root}")
    candidates = []
    for current, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in DEFAULT_EXCLUDES and not (Path(current) / d).is_symlink()]
        for filename in files:
            path = Path(current) / filename
            if path.is_symlink() or not _inside(path, root):
                continue
            proposed = _candidate_improvement(path)
            if proposed is None:
                continue
            original = path.read_text(encoding="utf-8")
            diff = "".join(difflib.unified_diff(original.splitlines(True), proposed.splitlines(True),
                                                  fromfile=str(path.relative_to(root)), tofile=str(path.relative_to(root)) + " (proposed)"))
            candidates.append((path, proposed, diff))
            if len(candidates) >= max_files:
                break
        if len(candidates) >= max_files:
            break
    changed = []
    for path, proposed, diff in candidates:
        item = {"path": path.relative_to(root).as_posix(), "diff": diff}
        if apply:
            backup_root = root / ".ecosystem-foundation" / "backups" / str(time.time_ns())
            backup = backup_root / path.relative_to(root)
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_bytes(path.read_bytes())
            path.write_text(proposed, encoding="utf-8")
            item["applied"] = True
            item["backup"] = backup.relative_to(root).as_posix()
        else:
            item["applied"] = False
        changed.append(item)
    return {"schema": "ecosystem-foundation.improvements.v1", "mode": "apply" if apply else "preview",
            "files_considered": len(candidates), "changes": changed,
            "code_formatter_adapters": formatter_inventory(root),
            "policy": "Only JSON formatting and safe text whitespace/newline normalization are applied. Native source formatters are detected but never executed implicitly."}


def sha256_file(path: Path, max_bytes: int = 64 * 1024 * 1024) -> str:
    if path.stat().st_size > max_bytes:
        raise FoundationError("File too large for bounded hashing")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def json_output(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=False)


def _default_profile_path(root: Path) -> Path:
    candidates = [root / "ecosystem-foundation" / "foundation.json", root / "foundation.json"]
    for item in candidates:
        if item.is_file():
            return item
    raise FoundationError("Cannot locate foundation.json; pass --profile explicitly")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Portable project and multimedia foundation")
    parser.add_argument("--root", default=".", help="Project root")
    parser.add_argument("--profile", help="Path to foundation.json")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("platform", help="Print host and cross-platform capabilities")
    sub.add_parser("analyze", help="Analyze project structure and declared capabilities")
    sub.add_parser("capabilities", help="List built-in media backend capabilities")
    media = sub.add_parser("media", help="Probe a media file or inspect PCM WAV")
    media.add_argument("path")
    media.add_argument("--decode-wav", action="store_true")
    consolidate = sub.add_parser("consolidate", help="Build a subsystem consolidation plan")
    improve = sub.add_parser("improve", help="Preview safe file improvements")
    improve.add_argument("--apply", action="store_true", help="Apply safe changes after creating backups")
    improve.add_argument("--max-files", type=int, default=1000)
    event = sub.add_parser("event", help="Append a local opt-in event")
    event.add_argument("type")
    event.add_argument("--details", default="{}")

    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    registry = MediaBackendRegistry()
    try:
        if args.command == "platform":
            result = host_info()
        elif args.command == "capabilities":
            result = {"schema": "ecosystem-foundation.media-backends.v1", "backends": registry.list(),
                      "host_required": ["h264", "hevc", "av1", "vp9", "aac", "mp3", "opus", "flac", "matroska", "iso-bmff"]}
        elif args.command == "media":
            probe = probe_media(Path(args.path))
            result = asdict(probe)
            if args.decode_wav:
                decoded = decode_pcm_wave(Path(args.path))
                result["decoded"] = {k: v for k, v in decoded.items() if k != "samples"}
                result["decoded"]["sample_count"] = len(decoded["samples"])
        else:
            profile_path = Path(args.profile).resolve() if args.profile else _default_profile_path(root)
            profile = load_profile(profile_path)
            if args.command == "analyze":
                result = analyze_project(root, profile)
            elif args.command == "consolidate":
                result = consolidation_plan(profile)
            elif args.command == "improve":
                result = improve_files(root, apply=args.apply, max_files=max(1, args.max_files))
            elif args.command == "event":
                try:
                    details = json.loads(args.details)
                except json.JSONDecodeError as exc:
                    raise FoundationError(f"--details must be valid JSON: {exc}") from exc
                if not isinstance(details, dict):
                    raise FoundationError("--details must be a JSON object")
                result = {"recorded": record_event(profile, root, args.type, details),
                          "mode": profile.get("observability", {}).get("mode", "local"),
                          "enabled": profile.get("observability", {}).get("enabled", False)}
            else:
                raise FoundationError(f"Unknown command: {args.command}")
        print(json_output(result))
        return 0
    except FoundationError as exc:
        print(f"foundation: error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"foundation: I/O error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())