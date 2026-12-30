"""Guarded UI bridge to SAM's existing capability service functions.

This module does not implement a second GitHub client. It validates a small
allow-list and delegates to sam.control_center, which owns policy and API IO.
"""
from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any

from sam import control_center

ActionHandler = Callable[..., object]

ACTION_HANDLERS: dict[str, ActionHandler] = {
    "create_branch": control_center.create_branch,
    "delete_branch": control_center.delete_branch,
    "dispatch_workflow": control_center.dispatch_workflow,
    "toggle_workflow": control_center.toggle_workflow,
    "cancel_workflow_run": control_center.cancel_workflow_run,
    "retry_run": control_center.retry_run,
    "submit_review": control_center.submit_review,
    "set_review_thread": control_center.set_review_thread,
    "request_reviewers": control_center.request_reviewers,
    "remove_reviewers": control_center.remove_reviewers,
    "create_issue": control_center.create_issue,
    "update_issue_fields": control_center.update_issue_fields,
    "comment_issue": control_center.comment_issue,
    "update_pull_metadata": control_center.update_pull_metadata,
    "change_pull_draft_state": control_center.change_pull_draft_state,
    "change_collaborator": control_center.change_collaborator,
    "change_workflow_file": control_center.change_workflow_file,
    "create_draft_release": control_center.create_draft_release,
    "publish_release": control_center.publish_release,
    "change_doc": control_center.change_doc,
}


def validate_action(action: str, payload: object) -> dict[str, Any]:
    """Validate an allow-listed function and its keyword arguments without IO."""
    handler = ACTION_HANDLERS.get(action)
    if handler is None:
        raise ValueError(f"Unsupported SAM action: {action!r}")
    if not isinstance(payload, dict):
        raise ValueError("Action payload must be a JSON object.")

    signature = inspect.signature(handler)
    parameters = signature.parameters
    accepted = {
        name for name, parameter in parameters.items()
        if parameter.kind in (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
    }
    required = {
        name for name, parameter in parameters.items()
        if parameter.default is inspect.Parameter.empty
        and parameter.kind in (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
    }
    supplied = set(payload)
    missing = sorted(required - supplied)
    unknown = sorted(supplied - accepted)
    if missing:
        raise ValueError("Missing required arguments: " + ", ".join(missing))
    if unknown:
        raise ValueError("Unknown arguments: " + ", ".join(unknown))
    return dict(payload)


def preview_action(action: str, payload: object) -> dict[str, object]:
    """Return a side-effect-free preview of the selected local action request."""
    arguments = validate_action(action, payload)
    return {
        "schema": "sam.native-action-preview.v1",
        "action": action,
        "arguments": arguments,
        "side_effects": "The existing SAM service may call GitHub after explicit APPLY confirmation.",
        "authority": "GitHub branch protection, permissions, reviews and required checks remain authoritative.",
    }


def execute_action(action: str, payload: object, confirmation: str) -> dict[str, object]:
    """Execute one allow-listed action only after the operator supplies APPLY."""
    if confirmation != "APPLY":
        raise ValueError("Explicit typed confirmation is required: APPLY.")
    arguments = validate_action(action, payload)
    handler = ACTION_HANDLERS[action]
    result = handler(**arguments)
    return {
        "schema": "sam.native-action-result.v1",
        "action": action,
        "status": "completed",
        "result": result,
    }
