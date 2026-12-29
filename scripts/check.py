"""Exercise the public MCP transport with synthetic data only."""
import argparse,asyncio,json,sys
from pathlib import Path
from datetime import timedelta
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client
import os

async def main(args):
    if args.http:
        port=int(os.getenv("SOLVED_EXILE_PORT","16221"))
        manager=streamable_http_client(f"http://127.0.0.1:{port}/mcp")
    else:
        manager=stdio_client(StdioServerParameters(command=sys.executable,args=[str(Path(__file__).with_name("server.py").absolute()),"--stdio"],env={k:v for k,v in os.environ.items() if k in ("POB2_CLI","SOLVED_EXILE_BROWSER","PLAYWRIGHT_BROWSERS_PATH","LOCALAPPDATA","PROGRAMFILES","PROGRAMFILES(X86)","SYSTEMROOT","TEMP","TMP","HOME","USERPROFILE","PATH")}))
    async with manager as streams:
        async with ClientSession(*streams[:2]) as c:
            await c.initialize()
            names={t.name for t in (await c.list_tools()).tools}
            assert {'local_compare','gem_variant','build_audit','damage_budget','pob4agents_check','inspect_pob2','ring_variant','frost_wall_example'}<=names
            async def call(tool,**params):
                r=await c.call_tool(tool,params,read_timeout_seconds=timedelta(seconds=300))
                if r.isError: raise RuntimeError(r.content[0].text[:200])
                data=r.structuredContent or json.loads(r.content[0].text)
                if "error" in data: raise RuntimeError(data)
                return data
            base=await call("inspect_pob2",code="demo-rare")
            variant=await call("ring_variant",code="demo-rare",slot="Ring 1")
            other=await call("inspect_pob2",code=variant["pob_code"])
            assert base["build"]["level"]=="70" and base["groups"]==other["groups"]
            assert "Call of the Brotherhood" in other["rings"]["Ring 1"] and "Prismatic Ring" in base["rings"]["Ring 1"]
            delta=await call("build_audit",code="demo-rare",second_code=variant["pob_code"])
            assert list(delta['changes'])==['gear'] and list(delta['changes']['gear'])==['Ring 1']
            gem=await call("gem_variant",code="demo-rare",group=1,gem=1,level=18)
            assert (await call("inspect_pob2",code=gem["pob_code"]))["groups"][0][0]=="Frost Wall 18"
            rate=await call("damage_budget",hits=[100,500],counts=[20,3],seconds=10,costs=[120,80])
            assert rate["total_per_second"]==350 and rate["mana_per_second"]==20
            assert "solved_calcs" not in names
            assert (await call("frost_wall_example"))["results"]["demo-rare"]["Lightning-Infused"]["Skill Average Hit"]
            print("Offline MCP OK:",", ".join(sorted(names)),flush=True)
            if args.pob:
                data=await call("pob4agents_check",code="demo-rare")
                assert data["ok"] and int(data["summary"]["level"])==70
                print("Local pob2 OK",data,flush=True)
            if args.live:
                data=await call("local_compare",code="demo-rare",swap_ring="Ring 1")
                a,b=[x["parts"] for x in data["builds"]]
                for x in (a,b):
                    assert x["Frost Wall"]["Skill Average Hit"] and x["Lightning-Infused"]["Skill Average Hit"]
                assert a["Lightning-Infused"]["resources"]["Mana"]!=b["Lightning-Infused"]["resources"]["Mana"]
                print("Live demo OK:",json.dumps(data,ensure_ascii=True))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--http",action="store_true")
    p.add_argument("--pob",action="store_true")
    p.add_argument("--live",action="store_true")
    asyncio.run(main(p.parse_args()))
