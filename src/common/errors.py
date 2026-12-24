"""Controlled pipeline exceptions."""


class ETLError(Exception):
    """Base class for expected, explainable pipeline failures."""


class ConfigError(ETLError):
    pass


class SchemaError(ETLError):
    """A source file lacks a required column."""


class EmptyInputError(ETLError):
    """A source file is empty."""


class DataQualityError(ETLError):
    """Valid-row percentage is below the configured threshold."""


class DatabaseUnavailableError(ETLError):
    pass


class SimulatedFailure(ETLError):
    """Deliberate failure used in demonstrations."""
