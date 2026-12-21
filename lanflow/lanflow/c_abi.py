"""Fixed, integer-only C records supported by both x86-64 targets."""
from __future__ import annotations

from dataclasses import dataclass

from .ast import RecordDecl


@dataclass(frozen=True)
class IntegerRecord:
    bits: int
    # (bit offset, scalar bit width) in source declaration order.
    fields: tuple[tuple[int, int], ...]


def integer_record(record: RecordDecl | None) -> IntegerRecord | None:
    if not record or record.type_params or not record.fields:
        return None
    widths = {"UInt8": 1, "UInt16": 2, "UInt32": 4, "Int32": 4, "UInt64": 8}
    offset, align, fields = 0, 1, []
    for field in record.fields:
        size = widths.get(field.type_name.name)
        if not size or field.type_name.args:
            return None
        align = max(align, size)
        offset = (offset + size - 1) // size * size
        fields.append((offset * 8, size * 8))
        offset += size
    size = (offset + align - 1) // align * align
    if size not in (1, 2, 4, 8):
        return None
    return IntegerRecord(size * 8, tuple(fields))
