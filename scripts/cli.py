"""Read local files or explicitly supplied public build links."""
import argparse,asyncio,json,sys
from pathlib import Path
from public_build import is_url
from server import local_compare,inspect_pob2,frost_wall_example

def read(name):
    if name in ("demo-rare","demo-cotb"): return name
    if is_url(name): return name
    if name.startswith(("//", "\\\\")):
        raise ValueError("Use a local file, not a network share.")
    if name=="-":
        data=sys.stdin.read(260001)
    else:
        with Path(name).open(encoding='utf-8-sig') as f:
            data=f.read(260001)
    if is_url(data):
        raise ValueError("Links in files or stdin are not followed. Supply an explicit URL argument.")
    return data
p=argparse.ArgumentParser(description="Use local code/XML files, explicit public build URLs or demo-rare. Planner .build files support inspect only.")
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
g.add_argument("--second",action="append",default=[],help="Repeat for up to seven additional builds, in order.")
g.add_argument("--ring",choices=["1","2"])
a=p.parse_args()
try:
    if a.action=="example": data=frost_wall_example()
    elif a.action in ("pob","audit"):
        from server import pob4agents_check, build_audit
        data=pob4agents_check(read(a.input)) if a.action=="pob" else build_audit(read(a.input),read(a.second) if a.second else "")
    elif a.action=="inspect": data=inspect_pob2(read(a.input))
    else:
        if len(a.second)>7: raise ValueError("Compare at most eight builds at once.")
        if [a.input,*a.second].count("-")>1: raise ValueError("Only one input can use stdin.")
        data=asyncio.run(local_compare(read(a.input),a.skill,swap_ring="Ring "+a.ring if a.ring else "",
                                       details=a.details,extra_codes=[read(s) for s in a.second]))
except (ValueError,OSError,KeyError,IndexError,TypeError) as e:
    data={"error":str(e) if isinstance(e,ValueError) else "Cannot read local input or build structure."}
print(json.dumps(data,indent=2,ensure_ascii=True))
if "error" in data: sys.exit(1)
