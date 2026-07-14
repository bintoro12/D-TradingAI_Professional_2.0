"""
TradingAI Professional 2.0

Unit Tests
protocols.py

Sprint 1.8
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Self

from src.core.protocols import (
    AsyncRepository,
    Copyable,
    Persistable,
    Repository,
    Resettable,
    Serializable,
    Validatable,
)

# ==============================================================================
# TEST FIXTURES
# ==============================================================================


class DummySerializable:

    def __init__(self, value: int = 1):
        self.value = value

    def to_dict(self) -> dict:
        return {"value": self.value}

    @classmethod
    def from_dict(cls, data):
        return cls(data["value"])

    def to_json(self) -> str:
        return f'{{"value": {self.value}}}'

    @classmethod
    def from_json(cls, value):
        return cls(1)


class DummyValidatable:

    def __init__(self):
        self.validated = False

    def validate(self):
        self.validated = True


class DummyCopyable:

    def __init__(self, value: int):
        self.value = value

    def copy(self) -> Self:
        return DummyCopyable(self.value)


class DummyResettable:

    def __init__(self):
        self.counter = 100

    def reset(self):
        self.counter = 0


class DummyPersistable:

    def __init__(self, value: int = 0):
        self.value = value

    def save(
        self,
        path: str | Path,
    ):
        Path(path).write_text(str(self.value))

    @classmethod
    def load(
        cls,
        path: str | Path,
    ):
        return cls(int(Path(path).read_text()))
    # ==============================================================================
# SERIALIZABLE
# ==============================================================================


def test_serializable_runtime():
    obj = DummySerializable()

    assert isinstance(obj, Serializable)


def test_to_dict():
    obj = DummySerializable(10)

    assert obj.to_dict() == {
        "value": 10,
    }


def test_from_dict():
    obj = DummySerializable.from_dict(
        {"value": 55}
    )

    assert obj.value == 55


def test_to_json():
    obj = DummySerializable(5)

    assert obj.to_json() == '{"value": 5}'


def test_from_json():
    obj = DummySerializable.from_json("{}")

    assert isinstance(
        obj,
        DummySerializable,
    )
    # ==============================================================================
# VALIDATABLE
# ==============================================================================


def test_validatable_runtime():
    obj = DummyValidatable()

    assert isinstance(
        obj,
        Validatable,
    )


def test_validate():
    obj = DummyValidatable()

    obj.validate()

    assert obj.validated
    # ==============================================================================
# COPYABLE
# ==============================================================================


def test_copyable_runtime():
    obj = DummyCopyable(100)

    assert isinstance(
        obj,
        Copyable,
    )


def test_copy():
    obj = DummyCopyable(100)

    copied = obj.copy()

    assert copied is not obj
    assert copied.value == 100
    # ==============================================================================
# RESETTABLE
# ==============================================================================


def test_resettable_runtime():
    obj = DummyResettable()

    assert isinstance(
        obj,
        Resettable,
    )


def test_reset():
    obj = DummyResettable()

    obj.reset()

    assert obj.counter == 0
    # ==============================================================================
# PERSISTABLE
# ==============================================================================


def test_persistable_runtime():
    obj = DummyPersistable()

    assert isinstance(
        obj,
        Persistable,
    )


def test_save_load(
    tmp_path,
):
    file = tmp_path / "model.txt"

    obj = DummyPersistable(123)

    obj.save(file)

    loaded = DummyPersistable.load(file)

    assert loaded.value == 123
    # ==============================================================================
# REPOSITORY FIXTURES
# ==============================================================================


class DummyRepository:

    def __init__(self):
        self._items: dict[int, str] = {}

    def add(self, entity: str) -> None:
        self._items[len(self._items)] = entity

    def update(self, entity: str) -> None:
        self._items[0] = entity

    def delete(self, entity: str) -> None:
        for key, value in list(self._items.items()):
            if value == entity:
                del self._items[key]
                return

    def get(self, identifier: int) -> str:
        return self._items[identifier]

    def exists(self, identifier: int) -> bool:
        return identifier in self._items

    def list(self) -> list[str]:
        return list(self._items.values())

    def count(self) -> int:
        return len(self._items)

    def clear(self) -> None:
        self._items.clear()


class DummyAsyncRepository:

    def __init__(self):
        self._items: dict[int, str] = {}

    async def add(self, entity: str) -> None:
        self._items[len(self._items)] = entity

    async def update(self, entity: str) -> None:
        self._items[0] = entity

    async def delete(self, entity: str) -> None:
        for key, value in list(self._items.items()):
            if value == entity:
                del self._items[key]
                return

    async def get(self, identifier: int) -> str:
        return self._items[identifier]

    async def exists(self, identifier: int) -> bool:
        return identifier in self._items

    async def list(self) -> list[str]:
        return list(self._items.values())

    async def count(self) -> int:
        return len(self._items)

    async def clear(self) -> None:
        self._items.clear()
        # ==============================================================================
# REPOSITORY
# ==============================================================================


def test_repository_runtime():
    repo = DummyRepository()

    assert isinstance(
        repo,
        Repository,
    )


def test_repository_add_get():
    repo = DummyRepository()

    repo.add("EURUSD")

    assert repo.get(0) == "EURUSD"


def test_repository_exists():
    repo = DummyRepository()

    repo.add("XAUUSD")

    assert repo.exists(0)


def test_repository_update():
    repo = DummyRepository()

    repo.add("BUY")
    repo.update("SELL")

    assert repo.get(0) == "SELL"


def test_repository_delete():
    repo = DummyRepository()

    repo.add("TEST")
    repo.delete("TEST")

    assert repo.count() == 0


def test_repository_list():
    repo = DummyRepository()

    repo.add("A")
    repo.add("B")

    assert repo.list() == [
        "A",
        "B",
    ]


def test_repository_clear():
    repo = DummyRepository()

    repo.add("A")
    repo.clear()

    assert repo.count() == 0


def test_async_repository_runtime():
    repo = DummyAsyncRepository()

    assert isinstance(
        repo,
        AsyncRepository,
    )
def test_async_repository_add():
    async def runner():
        repo = DummyAsyncRepository()

        await repo.add("BTC")

        assert await repo.get(0) == "BTC"

    asyncio.run(runner())

def test_async_repository_update():
    async def runner():
        repo = DummyAsyncRepository()

        await repo.add("BUY")
        await repo.update("SELL")

        assert await repo.get(0) == "SELL"

    asyncio.run(runner())
def test_async_repository_delete():
    async def runner():
        repo = DummyAsyncRepository()

        await repo.add("AAA")
        await repo.delete("AAA")

        assert await repo.count() == 0

    asyncio.run(runner())
def test_async_repository_clear():
    async def runner():
        repo = DummyAsyncRepository()

        await repo.add("AAA")
        await repo.clear()

        assert await repo.count() == 0

    asyncio.run(runner())
