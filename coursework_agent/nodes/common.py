"""Shared helpers for graph nodes."""

from __future__ import annotations

from typing import Callable

from coursework_agent.graph.state import CourseworkState, RuntimeDeps


NodeFn = Callable[[CourseworkState, RuntimeDeps], CourseworkState]


def bump_attempt(state: CourseworkState, node_name: str) -> CourseworkState:
    attempts = dict(state.get("node_attempts", {}))
    attempts[node_name] = attempts.get(node_name, 0) + 1
    state["node_attempts"] = attempts
    return state


def push_transition(state: CourseworkState, transition: str) -> CourseworkState:
    transitions = list(state.get("visited_transitions", []))
    transitions.append(transition)
    state["visited_transitions"] = transitions
    return state

