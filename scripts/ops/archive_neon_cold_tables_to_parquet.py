"""Verified streaming archival of Neon cold tables to Parquet on S3 (us-east-2) or R2.

Targets:
  - public.odds_pre_oct: public.odds WHERE "fetchedAt" < :odds_cutoff (default 2026-10-01T00:00:00Z)
  - lit.corpus_chunk: full table (dynamically casting USER-DEFINED pgvector columns to text)

Safety invariants:
  - Read-only --dry-run by default.
  - Strict 3-way verification BEFORE any purge is permitted:
      1) Source DB COUNT(*) == sum of rows across written Zstd Parquet part files
      2) Every written Parquet file passes pyarrow.parquet.ParquetFile metadata check
      3) Remote S3/R2 object head_object ContentLength == local byte size (for s3/r2 destinations)
  - Never creates S3 resources outside us-east-2 (SCP p-tc2pk760 guard) and never applies
    Glacier 30-day transitions on small churned files.
  - Purging requires an explicit separate `--purge --manifest <path> --confirm-purge <16-hex-prefix>`
    invocation, batched in chunked transactions.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Callable, Iterable, Sequence

import pyarrow as pa
import pyarrow.parquet as pq

ALLOWED_AWS_REGION = "us-east-2"
DEFAULT_ODDS_CUTOFF = "2026-10-01T00:00:00Z"
DEFAULT_R2_BUCKET = "gse-proof-exports"
SUPPORTED_TARGETS = ("odds_pre_oct", "corpus_chunk")
_VALID_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass(frozen=True)
class ParquetPartReceipt:
    filename: str
    local_path: str
    row_count: int
    byte_size: int
    sha256: str
    remote_key: str | None = None
    remote_verified: bool = False


def validate_s3_region(destination: str, aws_region: str) -> None:
    if destination == "s3" and aws_region != ALLOWED_AWS_REGION:
        raise ValueError(
            f"Refusing AWS S3 destination in region '{aws_region}'; "
            f"SCP p-tc2pk760 locks project 034220092205 to {ALLOWED_AWS_REGION}"
        )


def resolve_targets(table_arg: str) -> list[str]:
    if table_arg == "all":
        return list(SUPPORTED_TARGETS)
    if table_arg in SUPPORTED_TARGETS:
        return [table_arg]
    raise ValueError(f"Unsupported --table '{table_arg}'. Expected all|odds_pre_oct|corpus_chunk")


def quote_ident(name: str) -> str:
    if not _VALID_IDENT.match(name):
        raise ValueError(f"Invalid SQL identifier: {name!r}")
    return f'"{name}"'


def build_select_projection(columns: Sequence[tuple[str, str]]) -> tuple[list[str], str]:
    col_names: list[str] = []
    exprs: list[str] = []
    for col_name, data_type in columns:
        col_names.append(col_name)
        q = quote_ident(col_name)
        if str(data_type).upper() == "USER-DEFINED":
            exprs.append(f"{q}::text AS {q}")
        else:
            exprs.append(q)
    return col_names, ", ".join(exprs)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _normalize_cell(val: Any) -> Any:
    if val is None or isinstance(val, (str, int, float, bool)):
        return val
    if isinstance(val, datetime):
        return val.isoformat()
    if isinstance(val, (bytes, bytearray, memoryview)):
        return bytes(val)
    if isinstance(val, (dict, list)):
        return json.dumps(val, sort_keys=True, default=str)
    return str(val)


def write_streaming_parquet_parts(
    row_batches: Iterable[Sequence[Sequence[Any]]],
    column_names: Sequence[str],
    out_dir: Path,
    prefix: str,
    *,
    max_rows_per_file: int = 500_000,
) -> tuple[list[ParquetPartReceipt], int]:
    """Stream row batches into size-bounded Zstd Parquet parts and verify each file's metadata."""
    if max_rows_per_file <= 0:
        raise ValueError("max_rows_per_file must be positive")
    out_dir.mkdir(parents=True, exist_ok=True)

    receipts: list[ParquetPartReceipt] = []
    total_rows = 0
    part_idx = 0
    buf: list[Sequence[Any]] = []

    def _flush_part(rows_to_write: list[Sequence[Any]]) -> None:
        nonlocal part_idx, total_rows
        if not rows_to_write:
            return
        part_name = f"{prefix}_part_{part_idx:05d}.parquet"
        part_path = out_dir / part_name
        arrays: dict[str, list[Any]] = {name: [] for name in column_names}
        for row in rows_to_write:
            for col_i, col_name in enumerate(column_names):
                arrays[col_name].append(_normalize_cell(row[col_i]))
        table = pa.table(arrays)
        pq.write_table(table, part_path, compression="zstd")

        # Immediate independent Parquet metadata verification
        meta_rows = int(pq.ParquetFile(part_path).metadata.num_rows)
        if meta_rows != len(rows_to_write):
            raise RuntimeError(
                f"Parquet verification mismatch on {part_name}: "
                f"wrote {len(rows_to_write)}, metadata reported {meta_rows}"
            )
        byte_size = part_path.stat().st_size
        receipts.append(
            ParquetPartReceipt(
                filename=part_name,
                local_path=str(part_path),
                row_count=meta_rows,
                byte_size=byte_size,
                sha256=_sha256_file(part_path),
            )
        )
        total_rows += meta_rows
        part_idx += 1

    for batch in row_batches:
        for row in batch:
            buf.append(row)
            if len(buf) >= max_rows_per_file:
                _flush_part(buf)
                buf = []
    if buf:
        _flush_part(buf)

    return receipts, total_rows


def upload_and_verify_parts(
    parts: Sequence[ParquetPartReceipt],
    storage_client: Any,
    *,
    bucket: str,
    key_prefix: str,
    destination: str,
) -> list[ParquetPartReceipt]:
    """Upload Parquet parts and verify remote object byte size via head_object."""
    if destination == "local":
        return list(parts)
    if not bucket:
        raise ValueError(f"Bucket name is required for destination={destination}")

    verified: list[ParquetPartReceipt] = []
    clean_prefix = key_prefix.strip("/")
    for part in parts:
        remote_key = f"{clean_prefix}/{part.filename}" if clean_prefix else part.filename
        extra_args: dict[str, Any] = {}
        if destination == "s3":
            extra_args = {
                "ServerSideEncryption": "AES256",
                "Tagging": "Project=GSE&Owner=Garrett&CostCenter=GSE-Core",
            }
        storage_client.upload_file(part.local_path, bucket, remote_key, ExtraArgs=extra_args or None)
        head = storage_client.head_object(Bucket=bucket, Key=remote_key)
        remote_len = int(head.get("ContentLength", -1))
        if remote_len != part.byte_size:
            raise RuntimeError(
                f"Remote verification mismatch for s3://{bucket}/{remote_key}: "
                f"local={part.byte_size} bytes, remote={remote_len} bytes"
            )
        verified.append(
            ParquetPartReceipt(
                filename=part.filename,
                local_path=part.local_path,
                row_count=part.row_count,
                byte_size=part.byte_size,
                sha256=part.sha256,
                remote_key=remote_key,
                remote_verified=True,
            )
        )
    return verified


def build_manifest(
    *,
    target: str,
    schema_name: str,
    table_name: str,
    where_clause: str,
    source_count: int,
    parts: Sequence[ParquetPartReceipt],
    destination: str,
    bucket: str,
    region: str | None,
) -> dict[str, Any]:
    parquet_total_rows = sum(p.row_count for p in parts)
    if parquet_total_rows != source_count:
        raise RuntimeError(
            f"3-way verification failed for {schema_name}.{table_name}: "
            f"source_count={source_count}, parquet_total_rows={parquet_total_rows}"
        )
    if destination in ("s3", "r2"):
        for p in parts:
            if not p.remote_verified or not p.remote_key:
                raise RuntimeError(f"Unverified remote part in manifest: {p.filename}")

    core_payload = {
        "target": target,
        "schema": schema_name,
        "table": table_name,
        "where_clause": where_clause,
        "source_count": source_count,
        "parquet_total_rows": parquet_total_rows,
        "destination": destination,
        "bucket": bucket,
        "region": region,
        "parts": [
            {
                "filename": p.filename,
                "row_count": p.row_count,
                "byte_size": p.byte_size,
                "sha256": p.sha256,
                "remote_key": p.remote_key,
                "remote_verified": p.remote_verified,
            }
            for p in parts
        ],
    }
    manifest_sha256 = hashlib.sha256(
        json.dumps(core_payload, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return {
        **core_payload,
        "verified": True,
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "manifest_sha256": manifest_sha256,
        "purge_confirm_token": manifest_sha256[:16],
    }


def _target_spec(target: str, odds_cutoff: str) -> tuple[str, str, str]:
    if target == "odds_pre_oct":
        return ("public", "odds", f'"fetchedAt" < TIMESTAMPTZ \'{odds_cutoff}\'')
    if target == "corpus_chunk":
        return ("lit", "corpus_chunk", "TRUE")
    raise ValueError(f"Unknown target: {target}")


def inspect_cold_target(conn: Any, target: str, odds_cutoff: str) -> dict[str, Any]:
    schema_name, table_name, where_sql = _target_spec(target, odds_cutoff)
    fq = f"{quote_ident(schema_name)}.{quote_ident(table_name)}"
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*)::bigint FROM {fq} WHERE {where_sql};")
        row_count = int(cur.fetchone()[0] or 0)
        cur.execute("SELECT pg_total_relation_size(%s)::bigint;", (f"{schema_name}.{table_name}",))
        total_bytes = int(cur.fetchone()[0] or 0)
    return {
        "target": target,
        "table": f"{schema_name}.{table_name}",
        "where_clause": where_sql,
        "row_count": row_count,
        "table_total_bytes": total_bytes,
    }


def export_target(
    conn: Any,
    target: str,
    out_dir: Path,
    *,
    odds_cutoff: str = DEFAULT_ODDS_CUTOFF,
    destination: str = "local",
    bucket: str = "",
    aws_region: str = ALLOWED_AWS_REGION,
    key_prefix: str = "neon-cold-archive",
    storage_client: Any = None,
    batch_size: int = 50_000,
    max_rows_per_file: int = 500_000,
    cursor_factory: Callable[[Any, str], Any] | None = None,
) -> dict[str, Any]:
    validate_s3_region(destination, aws_region)
    schema_name, table_name, where_sql = _target_spec(target, odds_cutoff)
    fq = f"{quote_ident(schema_name)}.{quote_ident(table_name)}"

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = %s AND table_name = %s
            ORDER BY ordinal_position;
            """,
            (schema_name, table_name),
        )
        col_defs = [(str(r[0]), str(r[1])) for r in cur.fetchall()]
        if not col_defs:
            raise RuntimeError(f"No columns found for {schema_name}.{table_name}")

        cur.execute(f"SELECT COUNT(*)::bigint FROM {fq} WHERE {where_sql};")
        source_count = int(cur.fetchone()[0] or 0)

    col_names, projection_sql = build_select_projection(col_defs)
    select_sql = f"SELECT {projection_sql} FROM {fq} WHERE {where_sql};"

    def _stream_batches() -> Iterable[Sequence[Sequence[Any]]]:
        cur_name = f"archive_{target}"
        stream_cur = (
            cursor_factory(conn, cur_name)
            if cursor_factory is not None
            else conn.cursor(name=cur_name)
        )
        try:
            if hasattr(stream_cur, "itersize"):
                stream_cur.itersize = batch_size
            stream_cur.execute(select_sql)
            while True:
                rows = stream_cur.fetchmany(batch_size)
                if not rows:
                    break
                yield rows
        finally:
            stream_cur.close()

    target_dir = out_dir / target
    parts, _ = write_streaming_parquet_parts(
        _stream_batches(),
        col_names,
        target_dir,
        target,
        max_rows_per_file=max_rows_per_file,
    )
    verified_parts = upload_and_verify_parts(
        parts,
        storage_client,
        bucket=bucket,
        key_prefix=f"{key_prefix.strip('/')}/{target}",
        destination=destination,
    )
    manifest = build_manifest(
        target=target,
        schema_name=schema_name,
        table_name=table_name,
        where_clause=where_sql,
        source_count=source_count,
        parts=verified_parts,
        destination=destination,
        bucket=bucket,
        region=aws_region if destination == "s3" else ("auto" if destination == "r2" else None),
    )
    manifest_path = target_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def verify_manifest_for_purge(
    manifest: dict[str, Any],
    confirm_token: str,
    storage_client: Any = None,
) -> None:
    expected = str(manifest.get("purge_confirm_token") or "")
    if not expected or confirm_token != expected:
        raise ValueError(
            "Refusing purge: --confirm-purge token must match manifest purge_confirm_token"
        )
    if manifest.get("verified") is not True:
        raise ValueError("Refusing purge: manifest is not marked verified=true")
    parts = manifest.get("parts") or []
    source_count = int(manifest.get("source_count") or 0)
    part_sum = sum(int(p.get("row_count") or 0) for p in parts)
    if part_sum != source_count:
        raise ValueError(
            f"Refusing purge: manifest row mismatch ({part_sum} != {source_count})"
        )
    dest = manifest.get("destination")
    if dest in ("s3", "r2"):
        if storage_client is None:
            raise ValueError("Refusing purge: storage_client required to re-verify remote parts")
        bucket = str(manifest.get("bucket") or "")
        for p in parts:
            key = str(p.get("remote_key") or "")
            head = storage_client.head_object(Bucket=bucket, Key=key)
            if int(head.get("ContentLength", -1)) != int(p.get("byte_size", -2)):
                raise RuntimeError(
                    f"Refusing purge: remote byte verification failed for {bucket}/{key}"
                )


def purge_verified_target(
    conn: Any,
    manifest: dict[str, Any],
    confirm_token: str,
    *,
    storage_client: Any = None,
    delete_batch_size: int = 50_000,
) -> dict[str, Any]:
    verify_manifest_for_purge(manifest, confirm_token, storage_client=storage_client)
    schema_name = str(manifest["schema"])
    table_name = str(manifest["table"])
    where_clause = str(manifest["where_clause"])
    fq = f"{quote_ident(schema_name)}.{quote_ident(table_name)}"

    deleted_total = 0
    while True:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                WITH victims AS (
                  SELECT ctid FROM {fq} WHERE {where_clause} LIMIT {int(delete_batch_size)}
                )
                DELETE FROM {fq} t USING victims v WHERE t.ctid = v.ctid;
                """
            )
            batch_deleted = int(cur.rowcount or 0)
        conn.commit()
        deleted_total += batch_deleted
        if batch_deleted == 0:
            break

    return {
        "target": manifest["target"],
        "table": f"{schema_name}.{table_name}",
        "deleted_rows": deleted_total,
    }


def _make_storage_client(destination: str, aws_profile: str, aws_region: str) -> Any:
    if destination == "local":
        return None
    import boto3  # type: ignore[import-not-found]

    if destination == "s3":
        validate_s3_region(destination, aws_region)
        session = boto3.Session(profile_name=aws_profile, region_name=aws_region)
        return session.client("s3", region_name=aws_region)
    if destination == "r2":
        endpoint = os.environ.get("CLOUDFLARE_R2_ENDPOINT", "").strip()
        access_key = os.environ.get("R2_ACCESS_KEY_ID", "").strip()
        secret_key = os.environ.get("R2_SECRET_ACCESS_KEY", "").strip()
        if not endpoint or not access_key or not secret_key:
            raise SystemExit(
                "Missing R2 credentials (CLOUDFLARE_R2_ENDPOINT, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY)"
            )
        return boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name="auto",
        )
    raise ValueError(f"Unsupported destination: {destination}")


def _connect_pg(database_url: str) -> Any:
    try:
        import psycopg  # type: ignore[import-not-found]

        return psycopg.connect(database_url)
    except ImportError:
        import psycopg2  # type: ignore[import-not-found]

        return psycopg2.connect(database_url)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Archive Neon cold tables to Parquet on S3 (us-east-2) or R2 with 3-way verification."
    )
    parser.add_argument("--table", default="all", choices=("all", "odds_pre_oct", "corpus_chunk"))
    parser.add_argument("--odds-cutoff", default=DEFAULT_ODDS_CUTOFF)
    parser.add_argument("--destination", default="local", choices=("local", "s3", "r2"))
    parser.add_argument("--s3-bucket", default="")
    parser.add_argument("--r2-bucket", default=DEFAULT_R2_BUCKET)
    parser.add_argument("--aws-profile", default="gse")
    parser.add_argument("--aws-region", default=ALLOWED_AWS_REGION)
    parser.add_argument("--key-prefix", default="neon-cold-archive")
    parser.add_argument("--out-dir", default="tmp/neon-cold-archive")
    parser.add_argument("--batch-size", type=int, default=50_000)
    parser.add_argument("--max-rows-per-file", type=int, default=500_000)
    parser.add_argument("--export", action="store_true", help="Run streaming Parquet export + verification.")
    parser.add_argument("--purge", action="store_true", help="Purge Neon rows matching a verified manifest.")
    parser.add_argument("--manifest", default="", help="Path to manifest.json when --purge is used.")
    parser.add_argument("--confirm-purge", default="", help="16-hex prefix of manifest_sha256.")
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL_UNPOOLED") or os.environ.get("DATABASE_URL", ""),
    )
    args = parser.parse_args(argv)

    validate_s3_region(args.destination, args.aws_region)
    if not args.database_url:
        raise SystemExit("DATABASE_URL_UNPOOLED / DATABASE_URL is required")

    conn = _connect_pg(args.database_url)
    try:
        if args.purge:
            if not args.manifest:
                raise SystemExit("--manifest is required with --purge")
            manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
            dest = str(manifest.get("destination") or "local")
            client = _make_storage_client(dest, args.aws_profile, args.aws_region)
            res = purge_verified_target(conn, manifest, args.confirm_purge, storage_client=client)
            print(json.dumps(res, indent=2, sort_keys=True))
            return 0

        targets = resolve_targets(args.table)
        if not args.export:
            inspection = {
                "mode": "dry-run",
                "destination": args.destination,
                "aws_region": args.aws_region,
                "targets": [inspect_cold_target(conn, t, args.odds_cutoff) for t in targets],
            }
            print(json.dumps(inspection, indent=2, sort_keys=True))
            return 0

        bucket = args.s3_bucket if args.destination == "s3" else (args.r2_bucket if args.destination == "r2" else "")
        client = _make_storage_client(args.destination, args.aws_profile, args.aws_region)
        manifests = [
            export_target(
                conn,
                t,
                Path(args.out_dir),
                odds_cutoff=args.odds_cutoff,
                destination=args.destination,
                bucket=bucket,
                aws_region=args.aws_region,
                key_prefix=args.key_prefix,
                storage_client=client,
                batch_size=args.batch_size,
                max_rows_per_file=args.max_rows_per_file,
            )
            for t in targets
        ]
        print(json.dumps({"mode": "export", "manifests": manifests}, indent=2, sort_keys=True))
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
