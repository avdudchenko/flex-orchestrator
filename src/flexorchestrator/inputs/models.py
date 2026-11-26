"""``model_inputs`` entries: stored data a model variable is set from.

An entry is a fit selector (``dataset``, ``result``, ``ref_uris``,
``streams``, ``resolve`` or ``sparql``, with ``start``, ``end``, ``units`` and
``rename``) plus how its data is lined up with the model's time steps. After
``rename``, each column's name is the model path it sets.

Plain pydantic, so a study config carries it as data.
"""

import zoneinfo
from typing import Literal

import pandas as pd
from pydantic import Field, field_validator, model_validator

from flexorchestrator.fitting.models import Selector, _Strict

Agg = Literal["mean", "sum", "min", "max", "median", "first", "last"]
Gaps = Literal["interpolate", "ffill", "zero", "error"]
Reduce = Literal["mean", "last", "first", "min", "max", "median"]
TimestampMark = Literal["end", "start"]


class InputResample(_Strict):
    """How the samples in one time step combine.

    Which samples a step takes is set by the entry's ``timestamp``. With
    ``agg: sum`` and data coarser than the steps (hourly kWh on 15-minute
    steps), each sample's amount is split evenly over the steps its period
    covers. That needs the data's spacing to be a whole number of steps.

    Attributes:
        agg: How the samples in one step combine.
    """

    agg: Agg = "mean"


class ModelInput(Selector):
    """One ``model_inputs`` entry: a selector, then its alignment.

    Attributes:
        timezone: The facility's time zone (an IANA name such as
            ``"America/Los_Angeles"``). The model runs on that site's wall
            clock, so stored UTC timestamps are converted to it before they're
            lined up with the model's (naive) time steps. ``UTC`` by default:
            data stored in UTC means a model in UTC.
        timestamp: What a sample's timestamp marks: the ``end`` or the
            ``start`` of the period its value describes. flex-pse stamps a
            step by its start (the step stamped 17:00 runs 17:00 to 18:00),
            so with ``end`` the step stamped ``t`` takes the samples stamped
            in ``(t, t + dt]`` and with ``start`` those in ``[t, t + dt)``.
            ``end`` fits measured data: an instantaneous reading, or an
            average over the period just ended (meters, SCADA, historians,
            hour-ending prices). ``start`` fits data stamped like flex-pse:
            Green Button interval data, or a stored flex-pse result read
            onto the same steps (each value returns to its own index, rates
            and states alike). Unset, it's ``start`` for a ``result``
            selector and ``end`` for anything else. It applies to ``reduce``
            too.
        resample: How the samples in one time step combine; ``mean`` by
            default.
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

    timezone: str = "UTC"
    timestamp: TimestampMark | None = None
    resample: InputResample | None = None
    gaps: Gaps = "interpolate"
    limit: int | None = Field(default=None, ge=1)
    reduce: Reduce | None = None
    offset: str | None = None
    data_years: dict[int, int] | None = None

    @field_validator("timezone")
    @classmethod
    def _known_zone(cls, value: str) -> str:
        try:
            zoneinfo.ZoneInfo(value)
        except (zoneinfo.ZoneInfoNotFoundError, ValueError) as exc:
            raise ValueError(f"unknown time zone {value!r}") from exc
        return value

    @field_validator("offset")
    @classmethod
    def _an_offset(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                pd.Timedelta(value)
            except ValueError as exc:
                raise ValueError(f"offset {value!r} isn't a duration") from exc
        return value

    @model_validator(mode="after")
    def _default_timestamp(self) -> "ModelInput":
        # A stored result carries its time block's stamps: each step's start.
        if self.timestamp is None:
            self.timestamp = "start" if self.result is not None else "end"
        return self

    @model_validator(mode="after")
    def _reduce_alone(self) -> "ModelInput":
        if self.reduce is not None:
            given = {"resample", "gaps", "limit"} & self.model_fields_set
            if given:
                raise ValueError(
                    f"reduce gives one number, so {sorted(given)} don't apply"
                )
        return self


class InputSet(_Strict):
    """One value of a ``model_inputs`` sweep: a labelled set of entries.

    Attributes:
        label: What ``output_name`` renders the set as.
        inputs: The entries a task with this value uses.
    """

    label: str
    inputs: list[ModelInput] = Field(min_length=1)
