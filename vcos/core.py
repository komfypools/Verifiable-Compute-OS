import base64
import datetime
import hashlib
import json
import math
import os
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def sha(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and (not isinstance(value, float) or math.isfinite(value))


def _validate_artifact(artifact):
    if not isinstance(artifact, dict) or artifact.get("schema") != "vcos.compute/0.1":
        raise ValueError("unsupported artifact schema")
    op = artifact.get("op")
    if op in ("sum", "product"):
        values = artifact.get("values")
        if not isinstance(values, list) or not values or len(values) > 10000 or not all(_number(x) for x in values):
            raise ValueError("sum/product require 1..10000 finite numeric values")
        if any(isinstance(x, int) and x.bit_length() > 256 for x in values):
            raise ValueError("integer input exceeds 256 bits")
    elif op == "dot":
        values = artifact.get("values")
        if (not isinstance(values, list) or len(values) != 2 or
            not all(isinstance(row, list) for row in values) or
            not values[0] or len(values[0]) != len(values[1]) or len(values[0]) > 10000 or
            not all(_number(x) for row in values for x in row)):
            raise ValueError("dot requires two equal-length, non-empty finite numeric vectors")
        if any(isinstance(x, int) and x.bit_length() > 256 for row in values for x in row):
            raise ValueError("integer input exceeds 256 bits")
    elif op == "sha256":
        if not isinstance(artifact.get("text"), str) or len(artifact["text"].encode("utf-8")) > 1048576:
            raise ValueError("sha256 requires text no larger than 1 MiB")
    else:
        raise ValueError("unknown operation")
    allowed = {"schema", "op", "values"} if op in ("sum", "product", "dot") else {"schema", "op", "text"}
    if set(artifact) != allowed:
        raise ValueError("artifact contains missing or unexpected fields")


def _limits(resources):
    if not isinstance(resources, dict):
        raise ValueError("resources must be an object")
    required = {"vcpus", "memory_bytes", "wall_time_ms", "output_bytes"}
    if not required <= resources.keys():
        raise ValueError("resource limits are incomplete")
    if resources["vcpus"] != 1:
        raise ValueError("reference worker supports exactly one vCPU")
    if not isinstance(resources["memory_bytes"], int) or not 67108864 <= resources["memory_bytes"] <= 2147483648:
        raise ValueError("memory_bytes must be between 64 MiB and 2 GiB")
    if not isinstance(resources["wall_time_ms"], int) or not 1 <= resources["wall_time_ms"] <= 60000:
        raise ValueError("wall_time_ms must be between 1 and 60000")
    if not isinstance(resources["output_bytes"], int) or not 1 <= resources["output_bytes"] <= 1048576:
        raise ValueError("output_bytes must be between 1 and 1 MiB")


def _child_limits(memory_bytes, wall_ms):
    resource.setrlimit(resource.RLIMIT_AS, (memory_bytes, memory_bytes))
    cpu_seconds = max(1, (wall_ms + 999) // 1000)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 1))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1048576, 1048576))
    resource.setrlimit(resource.RLIMIT_NOFILE, (16, 16))


WORKER = r'''
import hashlib,json,math,sys
def sha(b): return "sha256:"+hashlib.sha256(b).hexdigest()
a=json.load(sys.stdin); op=a["op"]; v=a.get("values")
if op=="sum": z=sum(v)
elif op=="product":
 z=1
 for x in v: z*=x
elif op=="dot": z=sum(x*y for x,y in zip(v[0],v[1]))
elif op=="sha256": z=sha(a["text"].encode("utf-8"))
else: raise SystemExit(21)
print(json.dumps({"result":z},sort_keys=True,separators=(",",":"),allow_nan=False))
'''


def execute(manifest, artifact_bytes, key_path):
    required = {"schema_version", "task_id", "artifact", "entrypoint", "inputs", "execution_profile",
                "resources", "capabilities", "determinism", "verification_plan", "output_policy"}
    optional = {"tenant_ref", "expires_at", "nonce"}
    if not isinstance(manifest, dict) or set(manifest) - required - optional or not required <= set(manifest):
        raise ValueError("invalid manifest shape")
    if manifest["schema_version"] != "vcos.task-manifest/0.1":
        raise ValueError("unsupported manifest version")
    if manifest["entrypoint"] != "compute" or manifest["inputs"]:
        raise ValueError("reference slice accepts compute entrypoint and no external inputs")
    caps = manifest["capabilities"]
    if caps.get("network") or caps.get("filesystem") or any(x != "none" for x in caps.get("devices", [])):
        raise ValueError("requested capability is not supported")
    _limits(manifest["resources"])
    artifact_meta = manifest["artifact"]
    if len(artifact_bytes) != artifact_meta["size_bytes"] or sha(artifact_bytes) != artifact_meta["digest"]:
        raise ValueError("artifact size or SHA-256 mismatch")
    artifact = json.loads(artifact_bytes)
    if canon(artifact) != artifact_bytes:
        raise ValueError("artifact must be canonical JSON")
    _validate_artifact(artifact)

    started = time.monotonic_ns()
    with tempfile.TemporaryDirectory(prefix="vcos-worker-") as workdir:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", WORKER], input=artifact_bytes,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=workdir,
            env={"PATH": os.environ.get("PATH", "")},
            timeout=manifest["resources"]["wall_time_ms"] / 1000,
            preexec_fn=lambda: _child_limits(manifest["resources"]["memory_bytes"], manifest["resources"]["wall_time_ms"]),
        )
    elapsed = (time.monotonic_ns() - started) // 1_000_000
    if proc.returncode:
        raise RuntimeError("worker failed: " + proc.stderr.decode(errors="replace")[:500])
    if len(proc.stdout) > manifest["resources"]["output_bytes"]:
        raise RuntimeError("output limit exceeded")
    observed = json.loads(proc.stdout)
    op, values = artifact["op"], artifact.get("values")
    if op == "sum": expected = sum(values)
    elif op == "product":
        expected = 1
        for item in values: expected *= item
    elif op == "dot": expected = sum(x * y for x, y in zip(values[0], values[1]))
    else: expected = sha(artifact["text"].encode("utf-8"))
    if observed != {"result": expected}:
        raise RuntimeError("independent result check failed")

    key_path = Path(key_path)
    if key_path.exists():
        key = Ed25519PrivateKey.from_private_bytes(key_path.read_bytes())
    else:
        key = Ed25519PrivateKey.generate()
        key_path.parent.mkdir(parents=True, exist_ok=True)
        key_path.write_bytes(key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption()))
        os.chmod(key_path, 0o600)
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    receipt = {
        "schema_version": "vcos.execution-receipt/0.1", "receipt_id": "receipt-" + manifest["task_id"],
        "task_id": manifest["task_id"], "manifest_digest": sha(canon(manifest)),
        "artifact_digest": artifact_meta["digest"], "input_digests": [],
        "output": {"digest": sha(proc.stdout), "size_bytes": len(proc.stdout), "media_type": "application/json", "immutable_ref": None},
        "execution": {"profile_id": manifest["execution_profile"]["profile_id"],
            "worker_image_digest": manifest["execution_profile"]["worker_image_digest"],
            "runtime_id": "python-subprocess-reference/0.2", "backend_id": "host-cpu",
            "duration_ms": elapsed, "outcome": "completed", "resource_usage": {"wall_time_ms": elapsed},
            "teardown_confirmed": True},
        "checks": [{"check_id": "artifact-sha256", "method": "host-sha256", "outcome": "pass"},
            {"check_id": "result-reexecution", "method": "parent-evaluator", "outcome": "pass"}],
        "claims": {"integrity": "established", "policy": "established", "result": "established",
            "independent_reexecution": "established", "attestation": "unknown",
            "summary": "Host reference only; not Xen isolation or hardware attestation."},
        "signer": {"key_id": sha(public), "algorithm": "Ed25519", "signature": ""},
        "issued_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    signed_payload = canon(receipt)
    receipt["signer"]["signature"] = base64.b64encode(key.sign(signed_payload)).decode()
    receipt["signer"]["signed_payload_digest"] = sha(signed_payload)
    return receipt


def verify_receipt(receipt, public_key_bytes):
    if not isinstance(receipt, dict) or not isinstance(receipt.get("signer"), dict):
        raise ValueError("invalid receipt")
    signer = receipt["signer"]
    signature = base64.b64decode(signer["signature"], validate=True)
    public = Ed25519PublicKey.from_public_bytes(public_key_bytes)
    unsigned = json.loads(json.dumps(receipt))
    unsigned["signer"]["signature"] = ""
    unsigned["signer"].pop("signed_payload_digest", None)
    payload = canon(unsigned)
    if sha(public_key_bytes) != signer["key_id"] or sha(payload) != signer.get("signed_payload_digest"):
        raise ValueError("receipt key or payload digest mismatch")
    public.verify(signature, payload)
    return True
