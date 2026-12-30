import hashlib,json,os,subprocess,sys,tempfile,time,base64,datetime,resource
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
def canon(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def sha(b): return "sha256:"+hashlib.sha256(b).hexdigest()
def worker():
 a=json.load(sys.stdin); v=a.get("values"); op=a.get("op")
 if a.get("schema")!="vcos.compute/0.1": raise SystemExit(20)
 if op=="sum": z=sum(v)
 elif op=="product":
  z=1
  for x in v:z*=x
 elif op=="dot": z=sum(x*y for x,y in zip(v[0],v[1]))
 elif op=="sha256": z=sha(a["text"].encode())
 else: raise SystemExit(21)
 print(json.dumps({"result":z},sort_keys=True,separators=(",",":")))
def child(memory_bytes, wall_ms):
 resource.setrlimit(resource.RLIMIT_AS,(memory_bytes,memory_bytes));cpu=max(1,(wall_ms+999)//1000);resource.setrlimit(resource.RLIMIT_CPU,(cpu,cpu+1));resource.setrlimit(resource.RLIMIT_FSIZE,(1048576,1048576));resource.setrlimit(resource.RLIMIT_NOFILE,(16,16))
def execute(m,b,keypath):
 req={"schema_version","task_id","artifact","entrypoint","inputs","execution_profile","resources","capabilities","determinism","verification_plan","output_policy"}
 if set(m)-req-{"tenant_ref","expires_at","nonce"} or not req<=set(m) or m["schema_version"]!="vcos.task-manifest/0.1": raise ValueError("invalid manifest shape or version")
 if m["inputs"]: raise ValueError("reference slice accepts no external inputs")
 if m["capabilities"].get("network") or m["capabilities"].get("filesystem") or any(x!="none" for x in m["capabilities"].get("devices",[])): raise ValueError("capability not supported by reference worker")
 a=m["artifact"]
 if len(b)!=a["size_bytes"] or sha(b)!=a["digest"]: raise ValueError("artifact size or SHA-256 mismatch")
 art=json.loads(b)
 if canon(art)!=b: raise ValueError("artifact must be canonical JSON")
 started=time.monotonic_ns()
 with tempfile.TemporaryDirectory(prefix="vcos-worker-") as td:
  p=subprocess.run([sys.executable,"-I","-c",WORKER],input=b,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=td,env={"PATH":os.environ.get("PATH","")},timeout=m["resources"]["wall_time_ms"]/1000,preexec_fn=lambda:child(m["resources"]["memory_bytes"],m["resources"]["wall_time_ms"]))
 elapsed=(time.monotonic_ns()-started)//1000000
 if p.returncode: raise RuntimeError("worker failed: "+p.stderr.decode(errors="replace")[:500])
 if len(p.stdout)>m["resources"]["output_bytes"]: raise RuntimeError("output limit exceeded")
 got=json.loads(p.stdout);v=art.get("values");op=art.get("op")
 if op=="sum": expected=sum(v)
 elif op=="product":
  expected=1
  for x in v:expected*=x
 elif op=="dot": expected=sum(x*y for x,y in zip(v[0],v[1]))
 elif op=="sha256": expected=sha(art["text"].encode())
 else: raise ValueError("unknown operation")
 if got!={"result":expected}: raise RuntimeError("independent result check failed")
 keypath=Path(keypath)
 if keypath.exists(): key=Ed25519PrivateKey.from_private_bytes(keypath.read_bytes())
 else:
  key=Ed25519PrivateKey.generate();keypath.parent.mkdir(parents=True,exist_ok=True);keypath.write_bytes(key.private_bytes(serialization.Encoding.Raw,serialization.PrivateFormat.Raw,serialization.NoEncryption()));os.chmod(keypath,0o600)
 pub=key.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw)
 receipt={"schema_version":"vcos.execution-receipt/0.1","receipt_id":"receipt-"+m["task_id"],"task_id":m["task_id"],"manifest_digest":sha(canon(m)),"artifact_digest":a["digest"],"input_digests":[],"output":{"digest":sha(p.stdout),"size_bytes":len(p.stdout),"media_type":"application/json","immutable_ref":None},"execution":{"profile_id":m["execution_profile"]["profile_id"],"worker_image_digest":m["execution_profile"]["worker_image_digest"],"runtime_id":"python-subprocess-reference/0.1","backend_id":"host-cpu","duration_ms":elapsed,"outcome":"completed","resource_usage":{"wall_time_ms":elapsed},"teardown_confirmed":True},"checks":[{"check_id":"artifact-sha256","method":"host-sha256","outcome":"pass"},{"check_id":"result-reexecution","method":"parent-evaluator","outcome":"pass"}],"claims":{"integrity":"established","policy":"established","result":"established","independent_reexecution":"established","attestation":"unknown","summary":"Host reference only; not Xen isolation or hardware attestation."},"signer":{"key_id":sha(pub),"algorithm":"Ed25519","signature":""},"issued_at":datetime.datetime.now(datetime.timezone.utc).isoformat()}
 signed=canon(receipt);receipt["signer"]["signature"]=base64.b64encode(key.sign(signed)).decode();receipt["signer"]["signed_payload_digest"]=sha(signed)
 return receipt
WORKER='import json,sys,hashlib\ndef sha(b): return "sha256:"+hashlib.sha256(b).hexdigest()\na=json.load(sys.stdin);v=a.get("values");o=a.get("op")\nif a.get("schema")!="vcos.compute/0.1": raise SystemExit(20)\nif o=="sum":z=sum(v)\nelif o=="product":\n z=1\n for x in v:z*=x\nelif o=="dot":z=sum(x*y for x,y in zip(v[0],v[1]))\nelif o=="sha256":z=sha(a["text"].encode())\nelse:raise SystemExit(21)\nprint(json.dumps({"result":z},sort_keys=True,separators=(",",":")))'
