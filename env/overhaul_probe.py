"""A probe of Heimdall's own Python packages: each one's version, and the five facts the staff and the records lean on.

Run with the base's Python, or a venv3's (env/overhaul.sh). Prints one line a fact, `ok` or `NO`, and exits 1 if any is `NO`.
"""
import importlib.metadata as md
import io
import os
import sys
import tempfile

PACKAGES = ["msgspec", "pyzmq", "apsw", "fastavro", "zstandard", "uvloop", "pyarrow", "import-linter",
            "pytest-asyncio", "hypothesis"]


def curve():
    import zmq
    return zmq.has("curve"), f"libzmq {zmq.zmq_version()}"


def sqlite():
    import apsw
    v = apsw.sqlite_lib_version()
    return tuple(int(x) for x in v.split(".")[:2]) >= (3, 45), f"SQLite {v}"


def avro_levels():
    import fastavro
    schema = fastavro.parse_schema({"type": "record", "name": "R", "fields": [
        {"name": "i", "type": "long"}, {"name": "t", "type": "string"}]})
    records = [{"i": i, "t": f"step {i % 97} of the tool's output, line {i}"} for i in range(10_000)]
    sizes = {}
    for level in (1, 19):
        buf = io.BytesIO()
        fastavro.writer(buf, schema, records, codec="zstandard", codec_compression_level=level)
        sizes[level] = buf.tell()
    return sizes[19] < sizes[1], f"zstandard level 1: {sizes[1]} B, level 19: {sizes[19]} B"


def parquet():
    import pyarrow as pa
    import pyarrow.parquet as pq
    table = pa.table({"i": list(range(1000)), "t": [f"line {i}" for i in range(1000)]})
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "probe.parquet")
        pq.write_table(table, path, compression="zstd", compression_level=19)
        back = pq.read_table(path)
        codec = pq.ParquetFile(path).metadata.row_group(0).column(0).compression
    return back.equals(table), f"zstd 19 round trip, codec {codec}"


def uvloop_import():
    import uvloop
    return True, f"uvloop {uvloop.__version__}"


FACTS = {"zmq has CURVE": curve, "apsw's SQLite >= 3.45": sqlite,
         "fastavro zstandard level 19 < level 1": avro_levels, "pyarrow zstd 19 Parquet": parquet,
         "import uvloop": uvloop_import}


def main():
    print(f"python {sys.version.split()[0]} at {sys.executable}")
    for name in PACKAGES:
        print(f"{name:24} {md.version(name)}")
    failed = 0
    for name, fact in FACTS.items():
        try:
            ok, detail = fact()
        except Exception as exc:  # a probe reports, it does not stop at the first missing fact
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        failed += not ok
        print(f"{'ok' if ok else 'NO':3} {name}: {detail}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
