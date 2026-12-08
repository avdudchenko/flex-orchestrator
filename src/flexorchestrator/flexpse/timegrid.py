"""The flex-pse ``time_grid`` hook: a spec's or a built model's time points.

flex-signal reads a flowsheet spec's or a built model's time points
(:func:`flexsignal.integrations.flexpse.time_grid`); a design spec is read here,
one flowsheet per horizon, since flex-signal doesn't read design specs.
"""

from collections.abc import Mapping
from typing import Any

import pandas as pd
from flexsignal.integrations import flexpse as signal_flexpse

from flexorchestrator.errors import SpecError
from flexorchestrator.signals import reraised
from flexorchestrator.specs import is_design_spec


def time_grid(spec_or_model: Any) -> pd.DatetimeIndex | dict | None:
    """Return the time points of a flex-pse spec or model, per time block.

    For a flowsheet spec, the points ``flexops`` builds the model's time block
    on: from ``start_date`` (inclusive) to ``end_date`` (exclusive) every
    ``time_step``, in naive local time. For a built model, its time block's.

    A model with several time blocks has a time axis per **scope**, the block
    that holds each ``TimeBlock``. A design spec has one per horizon,
    ``horizon[<year>,<month>]``, with that horizon's dates; so does the merged
    model it builds. A hand-built model with ``m.plant_a.time_block`` and
    ``m.plant_b.time_block`` has scopes ``plant_a`` and ``plant_b``.

    Args:
        spec_or_model: A ``FlowsheetSpec`` or ``DesignSpec`` as JSON, or a
            built model. Not modified.

    Returns:
        The points, for one time block; ``{scope: points}`` for several;
        ``None`` if there's no time axis.

    Raises:
        SpecError: If a flowsheet has two time elements, the dates or step
            don't make a whole number of steps, or one block holds two time
            blocks.

    Example:
        >>> time_grid(spec)[:2]  # doctest: +SKIP
        DatetimeIndex(['2025-07-08 00:00:00', '2025-07-08 01:00:00'], ...)
        >>> sorted(time_grid(design_spec))  # doctest: +SKIP
        ['horizon[2030,1]', 'horizon[2030,7]', 'horizon[2035,1]', 'horizon[2035,7]']
    """
    with reraised(SpecError):
        if isinstance(spec_or_model, Mapping) and is_design_spec(spec_or_model):
            return _of_design(spec_or_model)
        return signal_flexpse.time_grid(spec_or_model)


def horizon_scope(year: int, month: int) -> str:
    """Return the path of a design study's horizon block, as Pyomo names it."""
    return f"horizon[{year},{month}]"


def time_scopes(model: Any) -> dict[str, Any]:
    """Return ``{scope: block}`` for every block of ``model`` holding a time block.

    The scope is the block's path from ``model`` (``""`` for the model
    itself); :func:`flexsignal.integrations.flexpse.time_scopes`.

    Raises:
        SpecError: If one block holds two time blocks.
    """
    with reraised(SpecError):
        return signal_flexpse.time_scopes(model)


def _of_design(spec: Mapping[str, Any]) -> dict[str, pd.DatetimeIndex | None]:
    # Imported here: flexpse.design imports flexdesign, which a flowsheet-only
    # install may not have.
    from flexdesign.build import expand_horizons

    from flexorchestrator.flexpse.design import load_design

    return {
        horizon_scope(year, month): signal_flexpse.time_grid(
            horizon.model_dump(mode="json")
        )
        for (year, month), horizon in expand_horizons(load_design(spec)).items()
    }
