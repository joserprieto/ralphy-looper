"""
Verification adapters — VerificationPort implementations.

Provides BackendVerifier which composes a BackendPort
to run verification prompts through existing AI backends.
"""

from __future__ import annotations

from ralph.adapters.verification.backend_verifier import BackendVerifier

__all__ = [
    "BackendVerifier",
]
