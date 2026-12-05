"""Run using local Seeed MCP runtime/bin/python. No network tools; statistics only."""
import asyncio,json,os,sys
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
async def main(path):
 b=Path(path).resolve();server=Path.home()/'.local/share/seeed-kicad-mcp/start';params=StdioServerParameters(command=str(server),env={**os.environ,'KICAD_PROJECT_PATHS':str(b.parent),'PYTHONDONTWRITEBYTECODE':'1'})
 async with stdio_client(params) as (r,w):
  async with ClientSession(r,w) as session:
   await session.initialize();resp=await session.call_tool('get_pcb_statistics',arguments={'file_path':str(b)});assert not resp.isError;print(json.dumps([v.text for v in resp.content],indent=2))
if __name__=='__main__':asyncio.run(main(sys.argv[1]))
