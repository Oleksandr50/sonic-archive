#!/usr/bin/env python3
import json,os,sys
from pathlib import Path
root=Path(__file__).resolve().parent
c=json.loads((root/'instance.json').read_text())
args=[sys.executable,str(root/'server/sonic.py'),'--users',str(root/'data/users.json'),'serve','--installed','--root',str(root/'music'),'--host',c['host'],'--port',str(c['port'])]
if c.get('api_v1') is True:args+=['--api-v1']
if c.get('managed_nas') is True:args+=['--managed-nas']
if c.get('allow_trash') is True:args+=['--allow-trash']
for key in ('downloads','arylic','filemanager'):
    if c.get(key+'_config'):args+=['--'+key+'-config',c[key+'_config']]
os.execv(sys.executable,args)
