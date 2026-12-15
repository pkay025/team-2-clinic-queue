"""
Adapter for the SMS gateway.

ADR-003 calls this an anti-corruption layer: the rest of the system knows
only `send_sms` and `GatewayError`, so swapping the simulated provider for
a real one touches this file and nothing else.

Constraint C-01 allows sandbox or simulated services only. The default
implementation here is a simulator, and it fails on purpose some of the
time so that the NFR-06 retry path is exercised in normal development
rather than only in a test.
"""

import os
import random


class GatewayError(RuntimeError):
    """The gateway refused or could not be reached."""


def send_sms(phone: str, body: str) -> None:
    """
    Hand one message to the gateway.

    Raises GatewayError on failure. Returns None on success.
    """
    failure_rate = float(os.environ.get("SMS_SIMULATED_FAILURE_RATE", "0.1"))

    if os.environ.get("SMS_GATEWAY_DOWN") == "1":
        raise GatewayError("gateway unavailable")

    if random.random() < failure_rate:  # noqa: S311 - simulation, not security
        raise GatewayError("gateway timeout")

    print(f"[SMS] to {phone}: {body}")
