import pickle,sys,datetime,re
from pathlib import Path
msgs=pickle.load(open(Path(__file__).resolve().parents[2]/'private'/'messages.pkl','rb'))
a=datetime.date.fromisoformat(sys.argv[1]);b=datetime.date.fromisoformat(sys.argv[2])
last=None
for i,m in enumerate(msgs):
    if not(a<=m['date']<=b) or m['sender']=='SYSTEM': continue
    if m['date']!=last:
        print(f"## {m['date']} {m['date'].strftime('%a')}"); last=m['date']
    t=re.sub(r'\s*\n\s*',' / ',m['text'].strip())
    s=m['sender']
    if s.startswith('+44'): s='#'+s[-4:]
    s=s.replace('Tony Blaikie','TB').replace('Jon Chiles','JonC')
    print(f"{i} {m['time']} {s}: {t[:600]}")
