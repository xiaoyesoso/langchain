import re
from importlib import metadata
from types import SimpleNamespace
from typing import Any

import pytest

from langchain_core.sys_info import print_sys_info


def _fake_distributions(
    monkeypatch: pytest.MonkeyPatch, versions: dict[str, str]
) -> None:
    """Make ``sys_info`` see ``versions`` (name -> version) as installed."""

    def distributions() -> list[Any]:
        return [SimpleNamespace(metadata={"Name": name}) for name in versions]

    def version(name: str) -> str:
        normalized = re.sub(r"[-_.]+", "-", name).lower()
        for installed, installed_version in versions.items():
            if re.sub(r"[-_.]+", "-", installed).lower() == normalized:
                return installed_version
        raise metadata.PackageNotFoundError(name)

    monkeypatch.setattr(metadata, "distributions", distributions)
    monkeypatch.setattr(metadata, "version", version)
    monkeypatch.setattr(metadata, "requires", lambda _name: None)


def test_print_sys_info() -> None:
    """Super simple test to that no exceptions are triggered when calling code."""
    print_sys_info()


def test_print_sys_info_lists_namespace_and_hyphenated_distributions(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Namespace packages and hyphenated distribution names are reported."""
    _fake_distributions(
        monkeypatch,
        {
            "langchain-core": "1.0.0",
            "langgraph": "1.2.0",
            "langgraph-checkpoint": "2.0.0",
            "deepagents-cli": "0.3.0",
            "langsmith": "0.16.0",
        },
    )

    print_sys_info()

    out = capsys.readouterr().out
    optional = out.partition("Optional packages not installed")[2]
    package_info = out.partition("Package Information\n")[2]
    # langchain_core is always surfaced to the top of the list.
    assert package_info.splitlines()[1] == "> langchain_core: 1.0.0"
    assert "> langgraph: 1.2.0" in package_info
    assert "> langgraph_checkpoint: 2.0.0" in package_info
    assert "> deepagents_cli: 0.3.0" in package_info
    assert "> deepagents_cli" not in optional
    # Not installed, so still listed as an optional package.
    assert "> deepagents" in optional


def test_print_sys_info_additional_pkgs(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Additional packages are looked up by distribution name."""
    _fake_distributions(monkeypatch, {"langchain-core": "1.0.0", "foo-pkg": "0.1.0"})

    print_sys_info(additional_pkgs=["foo_pkg"])

    out = capsys.readouterr().out
    assert "> foo_pkg: 0.1.0" in out
    assert "Optional packages not installed" in out
