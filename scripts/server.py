"""Local MCP bridge for the English Solved Exile web application."""
from pathlib import Path
import os, argparse
import asyncio
import base64, zlib, json, threading, time
from typing import Literal
from defusedxml.ElementTree import fromstring
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from samples import sample, encode, COTB
from tools_extra import register

HERE=Path(__file__).resolve().parent
PORT=int(os.environ.get("SOLVED_EXILE_PORT","16221"))
if not 1024<=PORT<=65535: raise ValueError("Choose a port between 1024 and 65535")
mcp=FastMCP("PoE2 AI Bridge",host="127.0.0.1",port=PORT,stateless_http=True,json_response=True,
    log_level="WARNING",transport_security=TransportSecuritySettings(
    enable_dns_rebinding_protection=True,allowed_hosts=[f"127.0.0.1:{PORT}",f"localhost:{PORT}"],allowed_origins=[]))
lock=threading.Lock()
last=0.0
def unpack(code):
    if not isinstance(code,str) or not 7<len(code)<260000: raise ValueError("Need a PoB2 code, not a path or URL.")
    code=code.strip().lstrip("\ufeff")
    if code in ("demo-rare","demo-cotb"): return sample(code=="demo-cotb")
    if code.startswith("<"): raw=code.encode()
    else:
        binary=base64.b64decode("".join(code.split())+"="*(-len("".join(code.split()))%4), altchars=b"-_",validate=True)
        z=zlib.decompressobj()
        raw=z.decompress(binary,1500000)
        if not z.eof or z.unused_data: raise ValueError("Invalid or oversized PoB export")
    root=fromstring(raw,forbid_dtd=True)
    if root.tag!="PathOfBuilding2" or root.find("Build") is None: raise ValueError("Expected PathOfBuilding2")
    return root

def active(root,group,attr):
    node=root.find(group+"s")
    if node is None: return []
    current=node.find(f"{group}Set[@id='{int(node.get(attr,'1'))}']")
    return current if current is not None else node

def rings(root):
    ids={i.get("id"):i for i in root.findall("Items/Item")}
    return {s.get("name"):ids.get(s.get("itemId")) for s in active(root,"Item","activeItemSet") if s.tag=="Slot" and s.get("name","").startswith("Ring ")}

def clean(s):
    return "\n".join(x.strip() for x in s.splitlines() if x.strip() and not x.strip().lower().startswith(("unique id:","account:","note:","source:")))

def item_text(item):
    # Solved Exile emits the item's lines after the ModRange children.
    return clean("".join(item.itertext()))

def groups(root):
    return [s for s in active(root,"Skill","activeSkillSet") if s.tag=="Skill"]

@mcp.tool()
def inspect_pob2(code:str)->dict:
    """Offline. Inspect one PoB2 code/XML, demo-rare or demo-cotb. Does not read files or contact Solved Exile."""
    root=unpack(code)
    b=root.find('Build')
    return {"build":{k:b.get(k) for k in ("className","ascendClassName","level","mainSocketGroup")},
        "rings":{k:item_text(v) if v is not None else None for k,v in rings(root).items()},
        "groups":[[g.get("nameSpec","")+" "+g.get("level","") for g in s.findall("Gem")] for s in groups(root)]}

@mcp.tool()
def ring_variant(code:str, slot:Literal["Ring 1","Ring 2"])->dict:
    """Offline. Make a separate PoB2 code with mid-roll Call of the Brotherhood, preserving the original. No upload."""
    root=unpack(code)
    original=rings(root).get(slot)
    if original is None: raise ValueError("Choose an occupied ring slot")
    old=item_text(original)
    items=root.find("Items")
    fresh=str(max(int(i.get("id")) for i in items.findall("Item"))+1)
    from xml.etree import ElementTree as ET
    item=ET.Element('Item',id=fresh)
    item.text="\n"+COTB+"\n"
    items.insert(0,item)
    active(root,"Item","activeItemSet").find("Slot[@name='"+slot+"']").set('itemId',fresh)
    return {"removed":old,"added":COTB,"pob_code":encode(root)}

@mcp.tool()
def frost_wall_example()->dict:
    """Offline. Compare recorded Solved Exile Calcs on two synthetic Stormweavers, NOT character DPS."""
    return json.loads((HERE/"example.json").read_text(encoding="utf-8"))

def prepare(root,skill):
    for el in list(root):
        if el.tag not in ('Build','Tree','Skills','Config','Items','Calcs'): root.remove(el)
    for b in root.findall("Build"):
        for child in list(b): b.remove(child)
    for el in root.iter():
        for k in list(el.attrib):
            if k.lower() in ("accountname","charactername","characterid","account","notes","author","itempburl","label","title"): del el.attrib[k]
        if el.tag=="Item":
            el.text="\n"+clean(el.text or "")+"\n"
            for child in el:
                child.tail="\n"+clean(child.tail or "")+"\n"
    if skill:
        idx=[i for i,s in enumerate(groups(root),1) if s.find("Gem") is not None and s.find("Gem").get("nameSpec")==skill]
        if len(idx)!=1: raise ValueError("Choose a unique primary skill name from inspect_pob2.")
        root.find("Build").set("mainSocketGroup",str(idx[0]))
    return root

build_audit, gem_variant, pob4agents_check, damage_budget = register(mcp, unpack, active, groups, item_text, prepare)

@mcp.tool()
async def local_compare(code:str, skill:str="Frost Wall", second_code:str="",
                        swap_ring:Literal["","Ring 1","Ring 2"]="", details:bool=False)->dict:
    """Use local Solved Exile Calcs. Needs Chrome and web access for initial app load with a synthetic sample only. Imports occur after blocking network access. No login, publishing, or online fallback. Pass PoB2 codes/XML. Use either second_code or swap_ring (mid-roll Call of the Brotherhood). Results in input order. Direct hits only, not trigger or overlap simulation."""
    from isolated import compare
    global last
    if swap_ring and swap_ring not in ("Ring 1", "Ring 2"): raise ValueError("Invalid ring slot")
    if second_code and swap_ring: raise ValueError("Use second_code or swap_ring, not both.")
    if swap_ring: second_code=ring_variant(code,swap_ring)["pob_code"]
    builds=[prepare(unpack(c),skill) for c in (code,second_code) if c]
    if not builds or not code: raise ValueError("Provide a PoB2 build.")
    if not lock.acquire(False): return {"error":"A simulation is already running."}
    try:
        if time.monotonic()-last<6: return {"error":"Wait six seconds between runs."}
        last=time.monotonic()
        return await asyncio.to_thread(compare,builds,skill,details)
    except Exception as e:
        return {"error":type(e).__name__,"message":str(e)[:160] if isinstance(e,ValueError) else "Local Calcs failed. No online fallback."}
    finally:
        lock.release()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--http",action="store_true")
    mode.add_argument("--stdio",action="store_true")
    args=parser.parse_args()
    mcp.run(transport="streamable-http" if args.http else "stdio")
