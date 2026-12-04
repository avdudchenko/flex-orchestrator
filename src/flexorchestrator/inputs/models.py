"""``model_inputs`` entries: stored data a model variable is set from.

An entry is a fit selector (``dataset``, ``result``, ``ref_uris``,
``streams``, ``resolve`` or ``sparql``, with ``start``, ``end``, ``units``,
``rename`` and ``timestamp``) plus how its data is lined up with the model's
time steps: the fields of flex-signal's
:class:`~flexsignal.handoff.GridOptions`, with its names, defaults and checks.
After ``rename``, each column's name is the model path it sets.

Plain pydantic, so a study config carries it as data.
"""

import copy
from typing import Any

from flexsignal.handoff import GridOptions, GridResample
from flexsignal.handoff.options import GridGaps, Reduce
from pydantic import Field, ValidationError, model_validator

from flexorchestrator.fitting.models import Selector, _Strict

ALIGNMENT = tuple(name for name in GridOptions.model_fields if name != "timestamp")
"""tuple[str, ...]: The fields of an entry that say how it's lined up; the rest
select its data. ``timestamp`` does both, and belongs to the selector."""


def _grid(name: str) -> Any:
    """GridOptions' field ``name``: its default, constraints and description."""
    return copy.deepcopy(GridOptions.model_fields[name])


class ModelInput(Selector):
    """One ``model_inputs`` entry: a selector, then its alignment.

    The alignment fields are :class:`flexsignal.handoff.GridOptions`', and
    :func:`flexsignal.handoff.to_grid` does the alignment. The selector's
    ``timestamp`` says which samples a step takes.

    Attributes:
        timezone: The facility's time zone (an IANA name such as
            ``"America/Los_Angeles"``). The model runs on that site's wall
            clock, so stored UTC timestamps are converted to it before they're
            lined up with the model's (naive) time steps. ``UTC`` by default:
            data stored in UTC means a model in UTC.
        resample: How the samples in one time step combine; ``mean`` by
            default. With ``agg: sum`` and data coarser than the steps (hourly
            kWh on 15-minute steps), each sample's amount is split evenly over
            the steps its period covers.
        gaps: A time step with no value is filled by ``interpolate`` (in
            time, the default), ``ffill`` (the last value carried forward) or
            ``zero``; ``error`` refuses any gap.
        limit: The longest run of missing steps ``interpolate`` or ``ffill``
            fills; a longer one fails.
        reduce: Set the variable to one number instead of a series: this
            statistic of the data over the model's horizon.
        offset: Read the data this far from the model's horizon, as a pandas
            offset (``"-365D"``: last year's data for this horizon).
        data_years: ``{modeled year: data year}``: a horizon in a modeled year
            reads the same calendar dates in the data year, before ``offset``.
            A design study's 2035 horizons can read 2025's data with
            ``{2035: 2025}``. A year not listed reads its own dates. A modeled
            29 February reads 28 February when the data year has none.
    """

    timezone: str = _grid("timezone")
    resample: GridResample | None = _grid("resample")
    gaps: GridGaps = _grid("gaps")
    limit: int | None = _grid("limit")
    reduce: Reduce | None = _grid("reduce")
    offset: str | None = _grid("offset")
    data_years: dict[int, int] | None = _grid("data_years")

    @model_validator(mode="after")
    def _valid_alignment(self) -> "ModelInput":
        try:
            self.grid_options()
        except ValidationError as exc:
            raise ValueError(
                "; ".join(e["msg"].removeprefix("Value error, ") for e in exc.errors())
            ) from None
        return self

    def grid_options(self) -> GridOptions:
        """Return the entry's alignment as flex-signal's ``GridOptions``."""
        given = self.model_dump(include=set(ALIGNMENT), exclude_unset=True)
        return GridOptions(**given, timestamp=self.timestamp)


class InputSet(_Strict):
    """One value of a ``model_inputs`` sweep: a labelled set of entries.

    Attributes:
        label: What ``output_name`` renders the set as.
        inputs: The entries a task with this value uses.
    """

    label: str
    inputs: list[ModelInput] = Field(min_length=1)
