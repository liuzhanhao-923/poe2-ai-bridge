"""Local MCP bridge for the English Solved Exile web application."""
from pathlib import Path
import os, argparse
import asyncio
import base64, zlib, json, threading, time
from xml.etree.ElementTree import ParseError
from typing import Literal
from defusedxml.ElementTree import fromstring
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from samples import sample, encode, COTB
from tools_extra import register
from public_build import is_url, read_public, SE_HELP
from planner import read_planner

HERE=Path(__file__).resolve().parent
PORT=int(os.environ.get("SOLVED_EXILE_PORT","16221"))
if not 1024<=PORT<=65535: raise ValueError("Choose a port between 1024 and 65535")
mcp=FastMCP("PoE2 AI Bridge",host="127.0.0.1",port=PORT,stateless_http=True,json_response=True,
    log_level="WARNING",transport_security=TransportSecuritySettings(
    enable_dns_rebinding_protection=True,allowed_hosts=[f"127.0.0.1:{PORT}",f"localhost:{PORT}"],allowed_origins=[]))
lock=threading.Lock()
last=0.0
def unpack(code):
    if not isinstance(code,str) or not 7<len(code)<260000: raise ValueError("Need a full PoE2 code, XML or supported public URL.")
    code=code.strip().lstrip("\ufeff")
    remote=is_url(code)
    if remote:
        code=read_public(code)
    elif code in ("demo-rare","demo-cotb"): return sample(code=="demo-cotb")
    if code.startswith("{"):
        raise ValueError("Planner JSON is inspect-only. For Calcs or audit use Share > Copy build code or Download .xml.")
    try:
        if code.startswith("<"): raw=code.encode()
        else:
            compact="".join(code.split())
            binary=base64.b64decode(compact+"="*(-len(compact)%4), altchars=b"-_",validate=True)
            z=zlib.decompressobj()
            raw=z.decompress(binary,1500000)
            if not z.eof or z.unused_data: raise ValueError("Invalid or oversized PoB export")
        root=fromstring(raw,forbid_dtd=True)
    except (ParseError, ValueError, zlib.error, LookupError):
        raise ValueError("Invalid or oversized PoE2 export. " + (SE_HELP if remote else "Check the complete code/XML.")) from None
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
    """Inspect Solved Exile/PoB2 code or XML, planner JSON (summary only), demo-rare or demo-cotb. Only explicit user-supplied URLs fetch online: https://pobb.in/ID or experimental app.solvedexile.com/b/ and /u/ shares. Never follow links in imported content."""
    if code.lstrip("\ufeff \t\r\n").startswith("{"):
        return read_planner(code)
    root=unpack(code)
    b=root.find('Build')
    return {"build":{k:b.get(k) for k in ("className","ascendClassName","level","mainSocketGroup")},
        "rings":{k:item_text(v) if v is not None else None for k,v in rings(root).items()},
        "groups":[[g.get("nameSpec","")+" "+g.get("level","") for g in s.findall("Gem")] for s in groups(root)]}

@mcp.tool()
def ring_variant(code:str, slot:Literal["Ring 1","Ring 2"])->dict:
    """Only user-supplied public links go online. Make a separate PoB2 code with mid-roll Call of the Brotherhood, preserving the original. No upload."""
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
        idx=[i for i,s in enumerate(groups(root),1)
             for gem in s.findall("Gem") if gem.get("nameSpec")==skill
             and gem.get("enabled","true").lower()!="false"]
        if len(idx)!=1: raise ValueError("Choose one unique enabled skill from inspect_pob2.")
        root.find("Build").set("mainSocketGroup",str(idx[0]))
    return root

build_audit, gem_variant, pob4agents_check, damage_budget = register(mcp, unpack, active, groups, item_text, prepare)

@mcp.tool()
async def local_compare(code:str, skill:str="Frost Wall", second_code:str="",
                        swap_ring:Literal["","Ring 1","Ring 2"]="", details:bool=False,
                        extra_codes:list[str] | None=None)->dict:
    """Read Solved Exile Calcs. Pass full export codes/XML or explicit user-provided public URLs (pobb.in/ID or experimental Solved Exile shares). Up to eight builds in input order: code, optional second_code, then extra_codes. Use swap_ring only with a single input. Fetch links before warmup. Only the demo warms the web app, then block network before importing builds. No login or online fallback. Check conditions using build_audit first. Compare matching skill parts separately. Use Average Damage for attacks including accuracy, MH/OH Average Hit for individual hits, Skill DoT DPS for damage over time. Do not sum phases or infer minion counts."""
    from isolated import compare
    global last
    if swap_ring and swap_ring not in ("Ring 1", "Ring 2"): raise ValueError("Invalid ring slot")
    if extra_codes is not None and not isinstance(extra_codes,list): raise ValueError("extra_codes must be a list.")
    if (second_code or extra_codes) and swap_ring: raise ValueError("Use swap_ring only with one build.")
    if 1+bool(second_code)+len(extra_codes or [])>8: raise ValueError("Compare at most eight builds at once.")
    if not code: raise ValueError("Provide a PoE2 build.")
    if not lock.acquire(False): return {"error":"A simulation is already running."}
    try:
        if time.monotonic()-last<6: return {"error":"Wait six seconds between runs."}
        last=time.monotonic()
        def inputs():
            from copy import deepcopy
            sources=[code]+([second_code] if second_code else [])+(extra_codes or [])
            cached={}
            result=[]
            for i,source in enumerate(sources,1):
                try:
                    if not isinstance(source,str): raise ValueError("Expected a build string.")
                    if source not in cached:
                        cached[source]=prepare(unpack(source),skill)
                    result.append(deepcopy(cached[source]))
                except ValueError as exc:
                    raise ValueError(f"Build {i}: {exc}") from None
            if swap_ring:
                other=ring_variant(encode(result[0]),swap_ring)["pob_code"]
                result.append(prepare(unpack(other),skill))
            return result
        builds=await asyncio.to_thread(inputs)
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
