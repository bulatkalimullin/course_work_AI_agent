"""Retry and recursion guard policy."""

from __future__ import annotations

import asyncio

from coursework_agent.graph.state import CourseworkState, RuntimeDeps


class RetryPolicy:
    async def backoff(self, attempt: int) -> None:
        await asyncio.sleep(min(0.1 * (2 ** max(attempt - 1, 0)), 1.0))

    def can_retry_node(self, state: CourseworkState, deps: RuntimeDeps, node_name: str) -> bool:
        node_attempts = state.get("node_attempts", {}).get(node_name, 0)
        global_budget = state.get("global_retry_budget", deps.config.global_retry_budget)
        return node_attempts < deps.config.max_node_attempts and global_budget > 0

    def consume_retry(self, state: CourseworkState, deps: RuntimeDeps) -> CourseworkState:
        current = state.get("global_retry_budget", deps.config.global_retry_budget)
        state["global_retry_budget"] = max(current - 1, 0)
        deps.stats.retries_total += 1
        return state

    def recursion_blocked(self, state: CourseworkState, deps: RuntimeDeps, transition: str) -> bool:
        transitions = state.get("visited_transitions", [])
        repeats = sum(1 for item in transitions if item == transition)
        blocked = repeats >= deps.config.recursion_transition_limit
        if blocked:
            deps.stats.recursion_blocks += 1
        return blocked

