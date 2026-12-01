"""Bound tabular inputs before allocating a full dataframe."""

import csv
import io
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

MAX_BYTES = 8 * 1024**2
MAX_ROWS, MAX_COLS, MAX_CELLS = 100_000, 128, 1_000_000


def bounds(rows: int, cols: int):
    if rows > MAX_ROWS or cols > MAX_COLS or rows * cols > MAX_CELLS:
        raise ValueError("Table exceeds row, column or cell limit.")


def read_table(name: str, data: bytes) -> pd.DataFrame:
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Empty file or upload exceeds 8 MiB.")
    ext = Path(name).suffix.lower()
    if ext == ".csv":
        if b"\x00" in data:
            raise ValueError("NUL bytes in CSV.")
        stream = io.StringIO(data.decode("utf-8-sig"), newline="")
        rows = csv.reader(stream, strict=True)
        try:
            header = next(rows, [])
            if (
                not header
                or any(not h.strip() for h in header)
                or len(set(header)) != len(header)
            ):
                raise ValueError("CSV needs unique nonempty headers.")
            bounds(0, len(header))
            for i, row in enumerate(rows, 1):
                bounds(i, len(header))
                if len(row) != len(header):
                    raise ValueError(f"Incorrect field count at record {i + 1}.")
        except csv.Error as exc:
            raise ValueError("Malformed CSV or oversized field.") from exc
        stream.seek(0)
        frame = pd.read_csv(stream, low_memory=False)
    elif ext == ".parquet":
        file = pq.ParquetFile(
            io.BytesIO(data),
            thrift_string_size_limit=MAX_BYTES,
            thrift_container_size_limit=100_000,
        )
        bounds(file.metadata.num_rows, file.metadata.num_columns)
        if (
            sum(
                file.metadata.row_group(i).total_byte_size
                for i in range(file.num_row_groups)
            )
            > 32 * 1024**2
        ):
            raise ValueError("Decoded parquet exceeds 32 MiB.")
        schema = file.schema_arrow
        if any(
            not (
                pa.types.is_integer(t)
                or pa.types.is_floating(t)
                or pa.types.is_boolean(t)
                or pa.types.is_string(t)
                or pa.types.is_large_string(t)
                or pa.types.is_temporal(t)
            )
            for t in schema.types
        ):
            raise ValueError("Only flat scalar Parquet columns are supported.")
        frame = file.read(use_threads=False).to_pandas(ignore_metadata=True)
    else:
        raise ValueError("Expected .csv or .parquet.")
    if frame.empty or not frame.columns.is_unique:
        raise ValueError("Expected a nonempty table with unique column names.")
    return frame
