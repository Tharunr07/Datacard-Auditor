"""Verdict-accuracy evaluation: scoring, and the direct-LLM baseline.

Design: ``docs/evaluation-protocol-priority-6.md``. This package sits outside ``llm`` because it
compares verdicts, which the extraction package must never see.
"""
