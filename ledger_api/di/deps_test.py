import unittest

from ledger_api.di.container import AppContainer
from ledger_api.di.deps import (
    bind_app_container,
    get_app_container,
    reset_app_container_for_tests,
)


class DepsTest(unittest.TestCase):
    def setUp(self) -> None:
        reset_app_container_for_tests()

    def tearDown(self) -> None:
        reset_app_container_for_tests()

    def test_get_fails_closed_when_unbound(self) -> None:
        with self.assertRaises(RuntimeError):
            get_app_container()

    def test_bind_once_then_get_returns_container(self) -> None:
        container = AppContainer()
        bind_app_container(container=container)
        self.assertIs(get_app_container(), container)

    def test_second_bind_raises(self) -> None:
        bind_app_container(container=AppContainer())
        with self.assertRaises(RuntimeError):
            bind_app_container(container=AppContainer())

    def test_reset_allows_another_bind(self) -> None:
        first = AppContainer()
        bind_app_container(container=first)
        reset_app_container_for_tests()
        second = AppContainer()
        bind_app_container(container=second)
        self.assertIs(get_app_container(), second)


if __name__ == "__main__":
    unittest.main()
