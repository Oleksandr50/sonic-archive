#!/usr/bin/env python3
import json,os,sys
from pathlib import Path
root=Path(__file__).resolve().parent
c=json.loads((root/'instance.json').read_text())
args=[sys.executable,str(root/'server/sonic.py'),'--users',str(root/'data/users.json'),'serve','--root',str(root/'music'),'--host',c['host'],'--port',str(c['port'])]
for key in ('downloads','arylic','filemanager'):
    if c.get(key+'_config'):args+=['--'+key+'-config',c[key+'_config']]
os.execv(sys.executable,args)
