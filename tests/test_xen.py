import subprocess
import tempfile
import unittest
from pathlib import Path

from vcos.xen import Domain, XenError, XenXL


NAME = "vcos-" + "a" * 32


class FakeXL:
    def __init__(self):
        self.domains = {}
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        command = args[1]
        if command == "domid":
            name = args[2]
            if name not in self.domains:
                return subprocess.CompletedProcess(args, 1, "", "Domain does not exist")
            return subprocess.CompletedProcess(args, 0, str(self.domains[name]), "")
        if command == "create":
            config = Path(args[-1])
            name = config.stem
            self.domains[name] = 42
            return subprocess.CompletedProcess(args, 0, "created", "")
        if command == "unpause":
            return subprocess.CompletedProcess(args, 0, "", "")
        if command == "destroy":
            self.domains.pop(args[2], None)
            return subprocess.CompletedProcess(args, 0, "", "")
        return subprocess.CompletedProcess(args, 1, "", "unsupported")


class XenAdapterTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / f"{NAME}.cfg").write_text("# admin-owned test config\n")
        self.fake = FakeXL()
        self.xl = XenXL(self.root, runner=self.fake)

    def tearDown(self):
        self.temp.cleanup()

    def test_lifecycle_paused_start_destroy(self):
        domain = self.xl.create_paused(NAME)
        self.assertEqual(domain, Domain(NAME, 42))
        self.xl.start(domain)
        self.xl.destroy(domain)
        self.xl.require_absent(NAME)
        commands = [call[0][1] for call in self.fake.calls]
        self.assertIn("create", commands)
        self.assertIn("unpause", commands)
        self.assertIn("destroy", commands)

    def test_refuses_task_controlled_name(self):
        with self.assertRaises(ValueError):
            self.xl.create_paused("../../etc/passwd")

    def test_refuses_config_outside_trusted_root(self):
        outside = self.root.parent / f"{NAME}.cfg"
        outside.write_text("# outside\n")
        try:
            (self.root / f"{NAME}.cfg").unlink()
            (self.root / f"{NAME}.cfg").symlink_to(outside)
            with self.assertRaises(ValueError):
                self.xl.create_paused(NAME)
        finally:
            outside.unlink(missing_ok=True)

    def test_refuses_identity_change_before_destroy(self):
        domain = self.xl.create_paused(NAME)
        self.fake.domains[NAME] = 99
        with self.assertRaisesRegex(XenError, "identity changed"):
            self.xl.destroy(domain)

    def test_shell_is_never_used(self):
        self.xl.create_paused(NAME)
        self.assertTrue(all(call[1]["shell"] is False for call in self.fake.calls))


if __name__ == "__main__":
    unittest.main()
