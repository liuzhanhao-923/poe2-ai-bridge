"""Use local code files without pasting them into AI chat."""
import argparse,asyncio,json,sys
from pathlib import Path
from server import local_compare,inspect_pob2,frost_wall_example

def read(name):
    if name in ("demo-rare","demo-cotb"): return name
    if name=="-": return sys.stdin.read(260001)
    with Path(name).open(encoding='utf-8-sig') as f: return f.read(260001)
p=argparse.ArgumentParser()
sub=p.add_subparsers(dest="action",required=True)
sub.add_parser("example")
sub.add_parser("pob").add_argument("input")
audit=sub.add_parser("audit")
audit.add_argument("input")
audit.add_argument("--second")
sub.add_parser("inspect").add_argument("input")
sim=sub.add_parser("compare")
sim.add_argument("input")
sim.add_argument("--skill",default="Frost Wall")
sim.add_argument("--details",action="store_true")
g=sim.add_mutually_exclusive_group()
g.add_argument("--second")
g.add_argument("--ring",choices=["1","2"])
a=p.parse_args()
if a.action=="example": data=frost_wall_example()
elif a.action in ("pob","audit"):
    from server import pob4agents_check, build_audit
    data=pob4agents_check(read(a.input)) if a.action=="pob" else build_audit(read(a.input),read(a.second) if a.second else "")
elif a.action=="inspect": data=inspect_pob2(read(a.input))
else:
    data=asyncio.run(local_compare(read(a.input),a.skill,read(a.second) if a.second else "","Ring "+a.ring if a.ring else "",a.details))
print(json.dumps(data,indent=2,ensure_ascii=True))
if "error" in data: sys.exit(1)
