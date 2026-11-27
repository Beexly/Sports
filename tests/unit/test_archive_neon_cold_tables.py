from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq
import pytest

from scripts.ops.archive_neon_cold_tables_to_parquet import (
    ALLOWED_AWS_REGION,
    build_manifest,
    build_select_projection,
    export_target,
    purge_verified_target,
    validate_s3_region,
    verify_manifest_for_purge,
)


class _FakeStorageClient:
    def __init__(self, tamper_size: bool = False) -> None:
        self.uploads: list[tuple[str, str, str, Any]] = []
        self.objects: dict[tuple[str, str], int] = {}
        self.tamper_size = tamper_size

    def upload_file(
        self, local_path: str, bucket: str, key: str, ExtraArgs: Any = None
    ) -> None:
        self.uploads.append((local_path, bucket, key, ExtraArgs))
        size = Path(local_path).stat().st_size
        self.objects[(bucket, key)] = size - 1 if self.tamper_size else size

    def head_object(self, Bucket: str, Key: str) -> dict[str, int]:
        if (Bucket, Key) not in self.objects:
            raise FileNotFoundError(f"Missing {Bucket}/{Key}")
        return {"ContentLength": self.objects[(Bucket, Key)]}


class _FakeCursor:
    def __init__(self, conn: "_FakePgConn", rows: list[tuple[Any, ...]]) -> None:
        self.conn = conn
        self.all_rows = rows
        self._result: list[tuple[Any, ...]] = []
        self._idx = 0
        self.rowcount = 0
        self.itersize = 100

    def __enter__(self) -> "_FakeCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def execute(self, sql: str, params: Any = None) -> None:
        self.conn.queries.append((sql, params))
        if "FROM information_schema.columns" in sql:
            self._result = [
                ("id", "text"),
                ("fetchedAt", "timestamp with time zone"),
                ("embedding", "USER-DEFINED"),
            ]
        elif "SELECT COUNT(*)::bigint" in sql:
            self._result = [(len(self.all_rows),)]
        elif sql.strip().startswith("SELECT ") and "FROM" in sql:
            self._result = list(self.all_rows)
            self._idx = 0
        elif "DELETE FROM" in sql:
            if not self.conn.remaining_deletes:
                self.rowcount = 0
            else:
                batch = min(50_000, self.conn.remaining_deletes)
                self.conn.remaining_deletes -= batch
                self.rowcount = batch

    def fetchall(self) -> list[tuple[Any, ...]]:
        return list(self._result)

    def fetchone(self) -> tuple[Any, ...]:
        return self._result[0]

    def fetchmany(self, size: int) -> list[tuple[Any, ...]]:
        chunk = self._result[self._idx : self._idx + size]
        self._idx += len(chunk)
        return chunk

    def close(self) -> None:
        return None


class _FakePgConn:
    def __init__(self, rows: list[tuple[Any, ...]]) -> None:
        self.rows = rows
        self.queries: list[tuple[str, Any]] = []
        self.remaining_deletes = len(rows)
        self.commits = 0

    def cursor(self, name: str | None = None) -> _FakeCursor:
        return _FakeCursor(self, self.rows)

    def commit(self) -> None:
        self.commits += 1


def test_scp_region_guard_blocks_non_use2_s3() -> None:
    validate_s3_region("s3", ALLOWED_AWS_REGION)
    validate_s3_region("r2", "us-east-1")
    with pytest.raises(ValueError, match="SCP p-tc2pk760"):
        validate_s3_region("s3", "us-east-1")


def test_projection_casts_user_defined_pgvector_columns_to_text() -> None:
    cols, expr = build_select_projection(
        [("id", "text"), ("embedding", "USER-DEFINED"), ("fetchedAt", "timestamp with time zone")]
    )
    assert cols == ["id", "embedding", "fetchedAt"]
    assert '"embedding"::text AS "embedding"' in expr


def test_streaming_export_and_3way_verification_to_s3_use2(tmp_path: Path) -> None:
    rows = [
        (f"row-{i}", datetime(2026, 9, 15, 12, i % 60, tzinfo=timezone.utc), f"[0.{i}, 1.0]")
        for i in range(5)
    ]
    conn = _FakePgConn(rows)
    s3 = _FakeStorageClient()

    manifest = export_target(
        conn,
        "odds_pre_oct",
        tmp_path,
        destination="s3",
        bucket="gse-cold-archive-use2",
        aws_region="us-east-2",
        storage_client=s3,
        batch_size=2,
        max_rows_per_file=2,
    )

    assert manifest["verified"] is True
    assert manifest["source_count"] == 5
    assert manifest["parquet_total_rows"] == 5
    assert len(manifest["parts"]) == 3  # 2 + 2 + 1
    assert len(s3.uploads) == 3
    for _, bucket, key, extra in s3.uploads:
        assert bucket == "gse-cold-archive-use2"
        assert key.startswith("neon-cold-archive/odds_pre_oct/")
        assert extra["ServerSideEncryption"] == "AES256"

    # Re-read actual Parquet files on disk to verify row counts independently
    disk_rows = sum(
        pq.ParquetFile(tmp_path / "odds_pre_oct" / p["filename"]).metadata.num_rows
        for p in manifest["parts"]
    )
    assert disk_rows == 5


def test_3way_verification_fails_closed_on_remote_size_or_row_mismatch(tmp_path: Path) -> None:
    rows = [("row-1", datetime(2026, 9, 1, tzinfo=timezone.utc), "[0.1]")]
    conn = _FakePgConn(rows)
    tampered_s3 = _FakeStorageClient(tamper_size=True)

    with pytest.raises(RuntimeError, match="Remote verification mismatch"):
        export_target(
            conn,
            "corpus_chunk",
            tmp_path,
            destination="s3",
            bucket="gse-cold-archive-use2",
            storage_client=tampered_s3,
        )

    with pytest.raises(RuntimeError, match="3-way verification failed"):
        build_manifest(
            target="odds_pre_oct",
            schema_name="public",
            table_name="odds",
            where_clause="TRUE",
            source_count=99,
            parts=[],
            destination="local",
            bucket="",
            region=None,
        )


def test_purge_requires_valid_token_and_remote_reverification(tmp_path: Path) -> None:
    rows = [("row-1", datetime(2026, 9, 1, tzinfo=timezone.utc), "[0.1]")] * 3
    conn = _FakePgConn(rows)
    r2 = _FakeStorageClient()
    manifest = export_target(
        conn,
        "odds_pre_oct",
        tmp_path,
        destination="r2",
        bucket="gse-proof-exports",
        storage_client=r2,
    )

    with pytest.raises(ValueError, match="Refusing purge"):
        verify_manifest_for_purge(manifest, "badtoken", storage_client=r2)

    res = purge_verified_target(
        conn,
        manifest,
        manifest["purge_confirm_token"],
        storage_client=r2,
        delete_batch_size=2,
    )
    assert res["deleted_rows"] == 3
    assert conn.commits >= 2
