import tempfile,unittest
from pathlib import Path
from vcos.core import canon,sha,execute
class T(unittest.TestCase):
 def manifest(self,b):
  return {"schema_version":"vcos.task-manifest/0.1","task_id":"test-1","artifact":{"digest":sha(b),"media_type":"application/json","size_bytes":len(b)},"entrypoint":"compute","inputs":[],"execution_profile":{"profile_id":"test","worker_image_digest":"sha256:"+"0"*64,"runtime_id":"test","backend_id":"cpu"},"resources":{"vcpus":1,"memory_bytes":268435456,"wall_time_ms":5000,"output_bytes":4096},"capabilities":{"network":[],"filesystem":[],"devices":["none"]},"determinism":{"mode":"strict"},"verification_plan":{"plan_id":"test","required_checks":["artifact-sha256","result-reexecution"]},"output_policy":{"retention":"discard-after-receipt","confidentiality":"public"}}
 def test_execute_and_sign(self):
  b=canon({"schema":"vcos.compute/0.1","op":"sum","values":[3,5,8,13]})
  with tempfile.TemporaryDirectory() as d:
   r=execute(self.manifest(b),b,Path(d)/"key");self.assertEqual(r["execution"]["outcome"],"completed");self.assertTrue(r["signer"]["signature"])
 def test_tamper(self):
  b=canon({"schema":"vcos.compute/0.1","op":"sum","values":[1,2]});m=self.manifest(b);m["artifact"]["digest"]="sha256:"+"0"*64
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaisesRegex(ValueError,"SHA-256"):execute(m,b,Path(d)/"key")
if __name__=="__main__":unittest.main()
