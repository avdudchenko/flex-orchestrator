"""The bridge to flex-signal, which does the data handoff to models.

flex-signal lines stored data up with a model's time steps
(:func:`flexsignal.handoff.to_grid`) and prepares it for a regressor
(:func:`flexsignal.handoff.fit_data`). This module turns what a selector read
into the :class:`~flexsignal.SignalFrame` those take, and flex-signal's errors
into the orchestrator's own.
"""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager

import pandas as pd
from flexsignal import SignalError, SignalFrame
from flexsignal.core.meta import TimestampMark

from flexorchestrator.errors import FlexOrchestratorError


def signal_frame(
    frame: pd.DataFrame,
    units: Mapping[str, str | None],
    timestamp: TimestampMark,
) -> SignalFrame:
    """Return selected data as a SignalFrame, every stream with one ``timestamp``.

    Args:
        frame: Float columns on a tz-aware (UTC) index.
        units: ``{column: unit or None}``.
        timestamp: What the stamps mark, ``"end"`` or ``"start"``.
    """
    return SignalFrame.from_frame(
        frame,
        units={c: u for c, u in units.items() if u and c in frame.columns},
        timestamp=timestamp,
    )


@contextmanager
def reraised(error: type[FlexOrchestratorError], prefix: str = "") -> Iterator[None]:
    """Raise flex-signal's errors as ``error``, the message after ``prefix``."""
    try:
        yield
    except SignalError as exc:
        raise error(f"{prefix}{exc}") from exc
