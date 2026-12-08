"""Package-specific exceptions.

Every failure the lab can anticipate has its own type so callers (and the CLI exit
codes) can tell a configuration mistake from a safety refusal from a service error.
"""


class LabError(Exception):
    """Base class for all expected lab failures."""


class ConfigError(LabError):
    """Required configuration is missing or malformed."""


class SafetyError(LabError):
    """A safety control refused the operation (e.g. non-sandbox target)."""


class SchemaValidationError(LabError):
    """A document does not conform to its JSON schema."""


class ScenarioError(LabError):
    """A scenario is internally inconsistent (unknown table or column, bad timing)."""


class IngestionError(LabError):
    """Uploading synthetic events to the workspace failed."""


class QueryError(LabError):
    """Querying the workspace failed or timed out."""
