"""sentinel_lab: synthetic-log detection validation lab for multitenant Microsoft Sentinel.

The package turns scenario files (synthetic activity plus expected outcomes) into
events, ingests them into a *sandbox* Log Analytics workspace, runs a detection's
KQL against only that run's data, and produces a schema-valid validation report.
"""

__version__ = "0.1.0"
