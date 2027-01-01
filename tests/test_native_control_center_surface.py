from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "sam_app.py").read_text(encoding="utf-8")


def _method_source(name: str) -> ast.FunctionDef:
    module = ast.parse(SOURCE)
    app = next(
        node for node in module.body
        if isinstance(node, ast.ClassDef) and node.name == "SamDesktopApp"
    )
    return next(node for node in app.body if isinstance(node, ast.FunctionDef) and node.name == name)


def test_native_control_center_exposes_the_read_models_from_the_operations_matrix() -> None:
    for kind in ("fleet", "pulls", "runs", "issues", "releases", "branches"):
        assert f'"{kind}"' in SOURCE
    assert "github_control.overview" in SOURCE
    assert "github_control.all_items(kind, self._selected_repo())" in SOURCE
    assert "github_control.branches_for(repo)" in SOURCE
    assert "github_control.local_audit" in SOURCE
    assert "github_control.resource_report" in SOURCE


def test_remote_collection_reads_run_off_the_tk_event_loop() -> None:
    assert "threading.Thread(" in SOURCE
    assert "self._events.put((label, value, renderer, None))" in SOURCE
    assert "self.root.after(100, self._poll_events)" in SOURCE


def test_auto_merge_request_requires_an_explicit_operator_confirmation() -> None:
    method = _method_source("request_auto_merge")
    calls = [
        node.func.attr
        for node in ast.walk(method)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
    ]
    assert "askyesno" in calls
    assert "queue" in calls
    assert "messagebox.askyesno" in ast.unparse(method)
    assert 'github_control.queue("request")' in ast.unparse(method)


def test_api_samples_are_not_presented_as_complete_collections() -> None:
    assert "First-page sample" in SOURCE
    assert "unavailable permissions remain explicit" in SOURCE


def test_native_application_has_no_http_server_or_browser_runtime() -> None:
    for forbidden in ("SimpleHTTPRequestHandler", "ThreadingHTTPServer", "webbrowser.open"):
        assert forbidden not in SOURCE



def test_native_guarded_action_panel_requires_preview_and_typed_apply() -> None:
    assert "def _build_guarded_actions_tab" in SOURCE
    assert "def preview_guarded_action" in SOURCE
    assert "def apply_guarded_action" in SOURCE
    assert "messagebox.askyesno" in SOURCE
    assert "simpledialog.askstring" in SOURCE
    assert 'confirmation != "APPLY"' in SOURCE
    assert "execute_action(action, payload, confirmation)" in SOURCE
