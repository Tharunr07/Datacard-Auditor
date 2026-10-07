"""Shared schema error type.

Defined once, in its own module, so that a failure raised while validating a verdict is
catchable by code that imported the error from the package root. Two separate classes with
the same name would silently break ``except SchemaError``.
"""


class SchemaError(ValueError):
    """A record does not satisfy the schema."""
