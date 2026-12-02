"""Print information about the system and langchain packages for debugging purposes."""

import platform
import re
import sys
from collections.abc import Sequence
from importlib import metadata


def _installed_distributions() -> dict[str, str]:
    """Map canonical distribution names to importable (underscored) package names.

    Keyed by canonical name so that case variants are deduplicated.
    """
    distributions: dict[str, str] = {}
    for dist in metadata.distributions():
        name = dist.metadata["Name"]
        if name:
            distributions.setdefault(
                re.sub(r"[-_.]+", "-", name).lower(), name.replace("-", "_")
            )
    return dict(sorted(distributions.items(), key=lambda item: item[1].lower()))


def _package_version(pkg: str) -> str | None:
    """Return the installed version of a distribution, or None if not found."""
    try:
        return metadata.version(pkg)
    except Exception:
        return None


def _get_sub_deps(packages: Sequence[str]) -> list[str]:
    """Get any specified sub-dependencies."""
    sub_deps = set()
    underscored_packages = {pkg.replace("-", "_") for pkg in packages}

    for pkg in packages:
        try:
            required = metadata.requires(pkg)
        except metadata.PackageNotFoundError:
            continue

        if not required:
            continue

        for req in required:
            # Extract package name (e.g., "httpx<1,>=0.23.0" -> "httpx")
            match = re.match(r"^([a-zA-Z0-9_.-]+)", req)
            if match:
                pkg_name = match.group(1)
                if pkg_name.replace("-", "_") not in underscored_packages:
                    sub_deps.add(pkg_name)

    return sorted(sub_deps, key=lambda x: x.lower())


def print_sys_info(*, additional_pkgs: Sequence[str] = ()) -> None:
    """Print information about the environment for debugging purposes.

    Args:
        additional_pkgs: Additional packages to include in the output.
    """
    # Packages that do not start with "langchain" or "langgraph".
    other_langchain_packages = [
        "langsmith",
        "deepagents",
        "deepagents_cli",
    ]

    # Look at installed distributions rather than ``pkgutil.iter_modules()``:
    # namespace packages such as ``langgraph`` have no ``__init__.py`` and are
    # skipped by ``iter_modules``.
    installed = _installed_distributions()
    prefix_pkgs = [
        name
        for key, name in installed.items()
        if key.startswith(("langchain", "langgraph"))
    ]

    all_packages = sorted(
        set(prefix_pkgs + other_langchain_packages + list(additional_pkgs))
    )

    # Always surface these packages to the top
    order_by = ["langchain_core", "langchain", "langchain_community", "langsmith"]

    for pkg in reversed(order_by):
        if pkg in all_packages:
            all_packages.remove(pkg)
            all_packages = [pkg, *list(all_packages)]

    system_info = {
        "OS": platform.system(),
        "OS Version": platform.version(),
        "Python Version": sys.version,
    }
    print()
    print("System Information")
    print("------------------")
    print("> OS: ", system_info["OS"])
    print("> OS Version: ", system_info["OS Version"])
    print("> Python Version: ", system_info["Python Version"])

    # Print out only langchain packages
    print()
    print("Package Information")
    print("-------------------")

    not_installed = []

    for pkg in all_packages:
        package_version = _package_version(pkg)
        if package_version is None:
            not_installed.append(pkg)
            continue
        print(f"> {pkg}: {package_version}")

    if not_installed:
        print()
        print("Optional packages not installed")
        print("-------------------------------")
        for pkg in not_installed:
            print(f"> {pkg}")

    sub_dependencies = _get_sub_deps(all_packages)

    if sub_dependencies:
        print()
        print("Other Dependencies")
        print("------------------")

        for dep in sub_dependencies:
            dep_version = _package_version(dep)
            if dep_version is not None:
                print(f"> {dep}: {dep_version}")


if __name__ == "__main__":
    print_sys_info()
