"""Bind and look up the process AppContainer.

Views call ``get_app_container()``. The container is bound once in
``AppConfig.ready()``. A missing bind fails closed. A second bind raises
unless a test reset is explicit.
"""

from ledger_api.di.container import AppContainer


_app_container: AppContainer | None = None


def bind_app_container(
    *,
    container: AppContainer,
) -> None:
    """Store the process container. A second bind raises."""
    global _app_container
    if _app_container is not None:
        raise RuntimeError("AppContainer already bound")
    _app_container = container


def get_app_container() -> AppContainer:
    """Return the bound container.

    Raises if ``AppConfig.ready()`` has not bound a container. This fails
    closed instead of constructing a second AppContainer.
    """
    if _app_container is None:
        raise RuntimeError(
            "AppContainer not bound; AppConfig.ready must call bind_app_container"
        )
    return _app_container


def reset_app_container_for_tests() -> None:
    """Clear the bound container so a test can bind again."""
    global _app_container
    _app_container = None
