import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.xen_host_smoke import make_config


class XenHostSmokeConfigTests(unittest.TestCase):
    def test_config_is_minimal_and_explicitly_pv(self):
        config = make_config(
            "vcos-" + "a" * 32,
            Path("/var/lib/vcos/worker"),
            64,
            1,
        )
        self.assertIn('kernel = "/var/lib/vcos/worker"', config)
        self.assertIn('type = "pv"', config)
        self.assertIn("memory = 64", config)
        self.assertIn("vcpus = 1", config)
        self.assertNotIn("vif", config)
        self.assertNotIn("disk", config)
        self.assertNotIn("pci", config)


if __name__ == "__main__":
    unittest.main()
