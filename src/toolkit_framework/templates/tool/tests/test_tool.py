"""Smoke tests for tool-{{name}}."""

from src import {{class_name}}


def test_name_matches_manifest() -> None:
    tool = {{class_name}}()
    assert tool.name == "{{name}}"


def test_version_matches_manifest() -> None:
    tool = {{class_name}}()
    assert tool.version == "{{version}}"


def test_configure_accepts_mapping() -> None:
    tool = {{class_name}}()
    tool.configure({"example": True})
