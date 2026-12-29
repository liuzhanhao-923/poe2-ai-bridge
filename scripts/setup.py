"""Install a private environment and print launcher snippets. Never edit client settings."""
import json,os,shutil,subprocess,sys,venv
from pathlib import Path

here=Path(__file__).resolve().parent
env=here.parent/'.venv'
exe=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
if not (3,11)<=sys.version_info[:2]<(3,14):
    raise SystemExit("Please run setup with Python 3.11, 3.12 or 3.13.")
if env.exists() and not (env/'pyvenv.cfg').exists():
    raise SystemExit("Unexpected .venv directory. Extract to a clean directory.")
uv=shutil.which('uv')
if not exe.exists():
    venv.EnvBuilder(with_pip=not uv).create(env)
req=['-r',str(here/'requirements.txt')]
cmd=[uv,'pip','install','--python',str(exe)] if uv else [str(exe),'-m','pip','install']
if not uv and subprocess.run([str(exe),'-m','pip','--version'],capture_output=True).returncode:
    subprocess.check_call([str(exe),'-m','ensurepip'])
subprocess.check_call(cmd+req)
subprocess.check_call([str(exe),str(here/'check.py')])
entry={"command":str(exe),"args":[str(here/'server.py'),"--stdio"]}
(here.parent/"mcp.local.json").write_text(json.dumps({"mcpServers":{"poe2-ai-bridge":entry}},ensure_ascii=False,indent=2),encoding="utf8")
print("JSON -- merge this entry into mcpServers:")
print(json.dumps({"mcpServers":{"poe2-ai-bridge":entry}},ensure_ascii=False,indent=2))
print("\nTOML -- add one table:")
print("[mcp_servers.poe2-ai-bridge]")
for key,val in entry.items():
    print(key+" = "+json.dumps(val,ensure_ascii=False))
print("tool_timeout_sec = 300")
print("\nHTTP if needed: run the virtual environment Python with scripts/server.py --http")
