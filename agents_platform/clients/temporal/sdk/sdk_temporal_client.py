"""SDK implementation of the Temporal client."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import override

from temporalio.client import Client

from agents_platform.clients.temporal.protocol import TemporalClient

ConnectFn = Callable[..., Awaitable[Client]]


class SdkTemporalClient(TemporalClient):
    """Connects once and reuses that Temporal client."""

    def __init__(
        self,
        *,
        address: str | None = None,
        namespace: str | None = None,
        api_key: str | None = None,
        connect: ConnectFn | None = None,
    ) -> None:
        self._address = address or ""
        self._namespace = namespace or "default"
        self._api_key = api_key or ""
        self._connect = connect or Client.connect
        self._client: Client | None = None
        self._lock = asyncio.Lock()

    @override
    async def get(self) -> Client:
        """Connect on the first call. Later calls return the same client."""
        if self._client is not None:
            return self._client
        async with self._lock:
            if self._client is None:
                api_key = self._api_key or None
                self._client = await self._connect(
                    self._address,
                    namespace=self._namespace,
                    api_key=api_key,
                    tls=api_key is not None,
                )
        connected_client = self._client
        if connected_client is None:
            raise RuntimeError("Temporal client is not connected")
        return connected_client


def provide_sdk_temporal_client(
    *,
    address: str,
    namespace: str,
    api_key: str,
) -> TemporalClient:
    """A Temporal client for this address, namespace, and API key."""
    return SdkTemporalClient(
        address=address,
        namespace=namespace,
        api_key=api_key,
    )
