"""Structured logging setup for the CallerIQ Call Gateway."""

import logging
import sys


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=level.upper(),
        stream=sys.stdout,
        format=(
            "%(asctime)s | level=%(levelname)s | service=call_gateway | "
            "logger=%(name)s | message=%(message)s"
        ),
        force=True,
    )
