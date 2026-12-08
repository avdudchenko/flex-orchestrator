"""Model inputs from stored data.

A ``model_inputs`` entry (:class:`ModelInput`) is a fit selector plus how its data lines
up with the model's time steps (flex-signal's ``GridOptions``);
:func:`~flexorchestrator.inputs.resolve.resolve` reads each entry's data and lines it up
with :func:`flexsignal.handoff.to_grid`, giving build overrides and a provenance record.
"""

from flexorchestrator.inputs.models import InputSet, ModelInput

__all__ = ["InputSet", "ModelInput"]
