"""Logging configuration for the CLI.

Diagnostics go to stderr so stdout stays reserved for results a caller might pipe.
"""

from __future__ import annotations

import logging
import sys


def configure_logging(verbose: bool) -> None:
    """Configure root logging.

    Args:
        verbose: When True, emit DEBUG detail; otherwise INFO.
    """
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
        force=True,
    )
    # The Azure SDK is chatty at DEBUG and logs request headers; keep it quiet
    # so verbose lab output never carries anything sensitive.
    logging.getLogger("azure").setLevel(logging.WARNING)
