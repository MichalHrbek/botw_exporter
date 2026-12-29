from __future__ import annotations

import oead
import dataclasses
from pathlib import Path
from typing import Any, Type, TypeVar, Union, get_args, get_origin, get_type_hints


T = TypeVar("T", bound="BymlDataclass")


@dataclasses.dataclass
class BymlDataclass:
    @classmethod
    def from_file(cls: Type[T], path: str | Path) -> T:
        data = Path(path).read_bytes()
        return cls.from_bytes(data)

    @classmethod
    def from_bytes(cls: Type[T], data: bytes) -> T:
        root = oead.byml.from_binary(data)
        return cls.from_byml(root)

    @classmethod
    def from_byml(cls: Type[T], node: Any) -> T:
        hints = get_type_hints(cls)
        kwargs: dict[str, Any] = {}

        for field in dataclasses.fields(cls):
            field_type = hints.get(field.name, Any)

            if field.name not in node:
                if field.default is not dataclasses.MISSING:
                    kwargs[field.name] = field.default
                elif field.default_factory is not dataclasses.MISSING:
                    kwargs[field.name] = field.default_factory()
                else:
                    raise KeyError(
                        f"Missing required BYML key '{field.name}' for {cls.__name__}"
                    )
                continue

            raw_value = node[field.name]
            kwargs[field.name] = cls._coerce_value(raw_value, field_type)

        return cls(**kwargs)

    @classmethod
    def _coerce_value(cls, value: Any, expected_type: Any) -> Any:
        if value is None:
            return None

        origin = get_origin(expected_type)
        args = get_args(expected_type)

        # Optional[X] / X | None (and general Unions)
        # NOTE: AHHHHHHHHHHH
        if origin is Union or str(origin) == "types.UnionType":
            non_none_args = [a for a in args if a is not type(None)]
            if len(non_none_args) == 1:
                return cls._coerce_value(value, non_none_args[0])

            # BYML array -> list / tuple option in union
            if isinstance(value, (oead.byml.Array, list, tuple)):
                for candidate in non_none_args:
                    c_origin = get_origin(candidate) or candidate
                    if c_origin in (tuple, list):
                        return cls._coerce_value(value, candidate)

            # BYML hash -> dict / nested BymlDataclass option in union
            if isinstance(value, (oead.byml.Hash, dict)):
                for candidate in non_none_args:
                    c_origin = get_origin(candidate) or candidate
                    if c_origin is dict or (
                        isinstance(candidate, type)
                        and issubclass(candidate, BymlDataclass)
                    ):
                        return cls._coerce_value(value, candidate)

            # primitives (float, int, str, bool, bytes)
            unwrapped = cls._unwrap_oead(value)
            for candidate in non_none_args:
                if isinstance(candidate, type) and isinstance(unwrapped, candidate):
                    return unwrapped

            return unwrapped

        # nested BymlDataclass
        if isinstance(expected_type, type) and issubclass(expected_type, BymlDataclass):
            return expected_type.from_byml(value)

        # list[T]
        if origin is list:
            item_type = args[0] if args else Any
            return [cls._coerce_value(item, item_type) for item in value]

        # dict[K, V]
        if origin is dict:
            val_type = args[1] if len(args) > 1 else Any
            return {
                str(k): cls._coerce_value(v, val_type) for k, v in value.items()
            }

        # tuple[A, B, C]
        if origin is tuple:
            return tuple(
                cls._coerce_value(item, item_type)
                for item, item_type in zip(value, args)
            )

        # Any
        if expected_type is Any:
            return cls._unwrap_oead(value)

        # primitive types (int, float, str, bool, bytes)
        unwrapped = cls._unwrap_oead(value)
        if isinstance(expected_type, type):
            try:
                return expected_type(unwrapped)
            except (TypeError, ValueError):
                return unwrapped

        return unwrapped

    @classmethod
    def _unwrap_oead(cls, value: Any) -> Any:
        if isinstance(value, (oead.S32, oead.U32, oead.S64, oead.U64)):
            return int(value)
        if isinstance(value, (oead.F32, oead.F64)):
            return float(value)
        if isinstance(value, oead.byml.Array):
            return [cls._unwrap_oead(v) for v in value]
        if isinstance(value, oead.byml.Hash):
            return {str(k): cls._unwrap_oead(v) for k, v in value.items()}
        return value