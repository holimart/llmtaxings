"""DPFDP7 XML generator for Czech personal income tax returns.

This package provides a complete pipeline:
    YAML input → Pydantic validation → tax calculation → XML assembly → XSD check
"""

from czech_tax.generator.engine import GeneratorEngine

__all__ = ["GeneratorEngine"]
