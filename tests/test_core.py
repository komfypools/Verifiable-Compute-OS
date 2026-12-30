import tempfile
import unittest
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from vcos.core import canon, sha, execute, verify_receipt

class T(unittest.TestCase):
    def manifest(self, data):
        return {
            "schema_version": "vcos.task-manifest/0.1", "task_id": "test-1",
            "artifact": {"digest": sha(data), "media_type": "application/json", "size_bytes": len(data)},
            "entrypoint": "compute", "inputs": [],
            "execution_profile": {"profile_id": "test", "worker_image_digest": "sha256:" + "0"*64, "runtime_id": "test", "backend_id": "cpu"},
            "resources": {"vcpus": 1, "memory_bytes": 268435456, "wall_time_ms": 5000, "output_bytes": 4096},
            "capabilities": {"network": [], "filesystem": [], "devices": ["none"]},
            "determinism": {"mode": "strict"},
            "verification_plan": {"plan_id": "test", "required_checks": ["artifact-sha256", "result-reexecution"]},
            "output_policy": {"retention": "discard-after-receipt", "confidentiality": "public"},
        }

    def test_execute_and_verify_signature(self):
        data = canon({"schema": "vcos.compute/0.1", "op": "sum", "values": [3, 5, 8, 13]})
        with tempfile.TemporaryDirectory() as directory:
            key_path = Path(directory) / "key"
            receipt = execute(self.manifest(data), data, key_path)
            raw = key_path.read_bytes()
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            public = Ed25519PrivateKey.from_private_bytes(raw).public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
            self.assertTrue(verify_receipt(receipt, public))

    def test_tamper_artifact(self):
        data = canon({"schema": "vcos.compute/0.1", "op": "sum", "values": [1, 2]})
        manifest = self.manifest(data)
        manifest["artifact"]["digest"] = "sha256:" + "0"*64
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                execute(manifest, data, Path(directory) / "key")

    def test_dot_rejects_mismatched_lengths(self):
        data = canon({"schema": "vcos.compute/0.1", "op": "dot", "values": [[1, 2, 3], [4, 5]]})
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "equal-length"):
                execute(self.manifest(data), data, Path(directory) / "key")

    def test_rejects_boolean_as_number(self):
        data = canon({"schema": "vcos.compute/0.1", "op": "sum", "values": [1, True]})
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "finite numeric"):
                execute(self.manifest(data), data, Path(directory) / "key")

    def test_rejects_unknown_artifact_fields(self):
        data = canon({"schema": "vcos.compute/0.1", "op": "sum", "values": [1], "extra": "ignored?"})
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "unexpected fields"):
                execute(self.manifest(data), data, Path(directory) / "key")

if __name__ == "__main__":
    unittest.main()
