import argparse,json,sys
from pathlib import Path
from .core import execute
def main():
 p=argparse.ArgumentParser();s=p.add_subparsers(dest="cmd",required=True);e=s.add_parser("execute");e.add_argument("manifest");e.add_argument("artifact");e.add_argument("--key",default=".vcos/dev.key");e.add_argument("--receipt",default="receipt.json");a=p.parse_args()
 try:
  m=json.loads(Path(a.manifest).read_text());r=execute(m,Path(a.artifact).read_bytes(),a.key);Path(a.receipt).write_text(json.dumps(r,indent=2)+"\n");print("verified:",r["output"]["digest"])
 except Exception as x:print("vcos:",x,file=sys.stderr);raise SystemExit(1)
if __name__=="__main__":main()
