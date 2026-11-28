"""Duck-typed OpenFeature KillSwitchStore adapter for EU AI Act Art. 14(4)(e).

Works with `openfeature-sdk` (LaunchDarkly, Flagsmith, PostHog, Statsig, etc.)
without requiring openfeature-sdk at import time.
"""

from __future__ import annotations

from typing import Any


class OpenFeatureKillSwitchStore:
    """Implements `KillSwitchStore` backed by an OpenFeature client.

    Supports fail-closed behavior (recommended for High-Risk AI): if the feature-flag
    provider throws or is unreachable, `fail_closed=True` halts automated execution.
    """

    def __init__(
        self,
        client: Any,
        *,
        flag_key: str,
        evaluation_context: dict[str, Any] | None = None,
        fail_closed: bool = True,
        default_reason: str = "Kill switch active via OpenFeature flag",
    ) -> None:
        self.client = client
        self.flag_key = flag_key
        self.evaluation_context = evaluation_context
        self.fail_closed = fail_closed
        self.default_reason = default_reason
        self._local_override: tuple[bool, str | None] | None = None

    def get_state(self) -> tuple[bool, str | None]:
        if self._local_override is not None:
            return self._local_override
        try:
            default_val = True if self.fail_closed else False
            if self.evaluation_context is not None:
                active = bool(self.client.get_boolean_value(self.flag_key, default_val, self.evaluation_context))
            else:
                active = bool(self.client.get_boolean_value(self.flag_key, default_val))
            return active, (self.default_reason if active else None)
        except Exception as exc:
            if self.fail_closed:
                return True, f"Fail-closed Art. 14 kill switch triggered (flag provider error: {exc})"
            return False, None

    def set_state(self, active: bool, reason: str | None) -> None:
        """Apply an immediate local emergency override (also update your remote flag provider!)."""
        self._local_override = (active, reason) if active else None
