import re,json,datetime
from pathlib import Path
PRIVATE=Path(__file__).resolve().parents[2]/'private'
lines=open(PRIVATE/'2026-whatsapp-chat.md',encoding='utf-8').read().split('\n')
msgs=[];date=None;cur=None
for ln in lines:
    m=re.match(r'^## (\d+ \w+ \d{4})$',ln)
    if m:
        date=datetime.datetime.strptime(m.group(1),'%d %B %Y').date(); cur=None; continue
    m=re.match(r'^\[(\d+:\d+)\] \*\*(.*?):\*\*(.*)$',ln)
    if m:
        cur={'date':date,'time':m.group(1),'sender':m.group(2),'text':m.group(3)}; msgs.append(cur); continue
    m=re.match(r'^\[(\d+:\d+)\] __(.*)__$',ln)
    if m:
        cur={'date':date,'time':m.group(1),'sender':'SYSTEM','text':m.group(2)}; msgs.append(cur); continue
    if ln.strip()=='---': cur=None; continue
    if cur is not None: cur['text']+='\n'+ln
import pickle
pickle.dump(msgs,open(PRIVATE/'messages.pkl','wb'))
print(len(msgs))
