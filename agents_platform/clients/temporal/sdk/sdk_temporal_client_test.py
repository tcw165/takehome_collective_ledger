import asyncio
import unittest
from typing import cast

from temporalio.client import Client

from agents_platform.clients.temporal.sdk.sdk_temporal_client import (
    ConnectFn,
    SdkTemporalClient,
)


class _RecordingConnect:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []
        self.client = object()

    async def __call__(self, *args: object, **kwargs: object) -> object:
        self.calls.append({"args": args, "kwargs": kwargs})
        return self.client


class SdkTemporalClientTest(unittest.TestCase):
    def test_get_connects_once_and_leaves_tls_off_without_an_api_key(self) -> None:
        connect = _RecordingConnect()
        client = SdkTemporalClient(
            address="localhost:7233",
            namespace="default",
            api_key="",
            connect=cast(ConnectFn, connect),
        )
        first, second = asyncio.run(_get_twice(client))
        self.assertIs(first, second)
        self.assertIs(first, connect.client)
        self.assertEqual(
            connect.calls,
            [
                {
                    "args": ("localhost:7233",),
                    "kwargs": {
                        "namespace": "default",
                        "api_key": None,
                        "tls": False,
                    },
                }
            ],
        )

    def test_get_turns_tls_on_when_an_api_key_is_set(self) -> None:
        connect = _RecordingConnect()
        client = SdkTemporalClient(
            address="temporal.example:7233",
            namespace="default",
            api_key="key",
            connect=cast(ConnectFn, connect),
        )
        first, second = asyncio.run(_get_twice(client))
        self.assertIs(first, second)
        self.assertEqual(
            connect.calls,
            [
                {
                    "args": ("temporal.example:7233",),
                    "kwargs": {
                        "namespace": "default",
                        "api_key": "key",
                        "tls": True,
                    },
                }
            ],
        )


async def _get_twice(client: SdkTemporalClient) -> tuple[Client, Client]:
    first = await client.get()
    second = await client.get()
    return first, second


if __name__ == "__main__":
    unittest.main()
