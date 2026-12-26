"""Bind and look up the agent API AppContainer.

A missing bind fails closed. ``create_app`` sets FastAPI dependency overrides.
"""

from typing import Annotated

from fastapi import Depends

from agent_api.di.container import AppContainer


def get_app_container() -> AppContainer:
    """Fail closed until ``create_app`` overrides this dependency."""
    raise RuntimeError("AppContainer not bound; create_app must set dependency_overrides")


AppContainerDep = Annotated[AppContainer, Depends(get_app_container)]
