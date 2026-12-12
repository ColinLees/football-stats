import json,itertools,datetime,collections
from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment,Border,Side
from openpyxl.utils import get_column_letter as L
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.chart import BarChart,Reference

from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
d=json.load(open(ROOT/'data'/'seasons'/'2026'/'matches.json',encoding='utf-8'))['matches']
G=collections.Counter()
for m in d:
    for p in m['whites']+m['colours']: G[p]+=1
players=[p for p,_ in sorted(G.items(),key=lambda x:(-x[1],x[0]))]
n=len(players); N=len(d)
F='Arial'
f_n=Font(name=F,size=10); f_b=Font(name=F,size=10,bold=True); f_h=Font(name=F,size=10,bold=True,color='FFFFFF')
f_t=Font(name=F,size=14,bold=True); f_s=Font(name=F,size=9,italic=True,color='666666'); f_in=Font(name=F,size=10,bold=True,color='0000FF')
fill_h=PatternFill('solid',fgColor='1F4E3D'); fill_g=PatternFill('solid',fgColor='EDEDED'); fill_y=PatternFill('solid',fgColor='FFF2CC'); fill_in=PatternFill('solid',fgColor='FFFF00')
thin=Side(style='thin',color='D0D0D0'); box=Border(left=thin,right=thin,top=thin,bottom=thin)
ctr=Alignment(horizontal='center',vertical='center')
wb=Workbook()

# ---------- Match Data ----------
md=wb.active; md.title='Match Data'
P0=8  # first player col (H)
heads=['Match date','Team sheet date','Whites score','Colours score','Winner','Winner code','Result source']+players
for c,h in enumerate(heads,1):
    x=md.cell(1,c,h); x.font=f_h; x.fill=fill_h; x.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True,text_rotation=90 if c>=P0 else 0)
md.row_dimensions[1].height=62
for r,m in enumerate(d,2):
    res=m['result']
    md.cell(r,1,datetime.date.fromisoformat(m['match_date'])).number_format='dd mmm yyyy'
    md.cell(r,2,datetime.date.fromisoformat(m['team_sheet_date'])).number_format='dd mmm yyyy'
    md.cell(r,3,res['whites_score']); md.cell(r,4,res['colours_score'])
    md.cell(r,5,res['winner'])
    md.cell(r,6,f'=IF(E{r}="Whites","W",IF(E{r}="Colours","C","D"))')
    g=md.cell(r,7,'Inferred (season table)' if res.get('source')=='inferred' else ('Added by hand' if res.get('source')=='manual' else 'Chat'))
    if res.get('source')=='inferred': g.fill=fill_y
    for p in m['whites']: md.cell(r,P0+players.index(p),'W')
    for p in m['colours']: md.cell(r,P0+players.index(p),'C')
    for c in range(1,P0+n):
        x=md.cell(r,c); x.font=f_n
        if c>=6: x.alignment=ctr
md.freeze_panes='H2'
for c,w in zip('ABCDEFG',[13,15,9,9,10,9,22]): md.column_dimensions[c].width=w
for c in range(P0,P0+n): md.column_dimensions[L(c)].width=4.5
md.cell(N+3,1,'W = player was on Whites, C = on Colours. Final teams after substitutions, taken from the WhatsApp chat. Yellow rows: no result was posted in the chat, so the winner was inferred from the final season table.').font=f_s
last=P0+n-1
def col(i): 
    c=L(P0+i); return f"'Match Data'!${c}$2:${c}${N+1}"
CODE=f"'Match Data'!$F$2:$F${N+1}"
MDR=f"'Match Data'!${L(P0)}$2:${L(last)}${N+1}"
HDR=f"'Match Data'!${L(P0)}$1:${L(last)}$1"

def matrix(ws,top,title,sub,cellf,diagf,fmt):
    ws['A1']=title; ws['A1'].font=f_t
    ws['A2']=sub; ws['A2'].font=f_s
    hr=top
    ws.row_dimensions[hr].height=62
    for j,p in enumerate(players):
        x=ws.cell(hr,2+j,p); x.font=f_h; x.fill=fill_h; x.alignment=Alignment(horizontal='center',vertical='bottom',text_rotation=90)
        ws.column_dimensions[L(2+j)].width=5.6
        y=ws.cell(hr+1+j,1,p); y.font=f_h; y.fill=fill_h
    ws.column_dimensions['A'].width=13
    ws.cell(hr,1).fill=fill_h
    for i in range(n):
        for j in range(n):
            x=ws.cell(hr+1+i,2+j)
            if i==j:
                x.value=diagf(i,hr+1+i,2+j); x.fill=fill_g; x.font=Font(name=F,size=9,italic=True,color='555555')
            else:
                x.value=cellf(i,j,hr+1+i,2+j); x.font=Font(name=F,size=9)
            x.alignment=ctr; x.number_format=fmt; x.border=box
    # conditional formatting ranges excluding diagonal
    rngs=[]
    for i in range(n):
        r=hr+1+i
        if i>0: rngs.append(f'B{r}:{L(1+i)}{r}')
        if i<n-1: rngs.append(f'{L(3+i)}{r}:{L(1+n)}{r}')
    return ' '.join(rngs)

# ---------- Teammate Games ----------
tg=wb.create_sheet('Teammate Games')
HR=4
def tg_cell(i,j,r,c): return f'=SUMPRODUCT(({col(i)}<>"")*({col(i)}={col(j)}))'
def tg_diag(i,r,c): return f'=COUNTIF({col(i)},"?*")'
rng=matrix(tg,HR,'Games played on the same team','Number of matches in 2026 where both players were on the same side. Grey diagonal = games played by that player.',tg_cell,tg_diag,'0')
tg.conditional_formatting.add(rng,ColorScaleRule(start_type='num',start_value=0,start_color='FFFFFF',end_type='num',end_value=25,end_color='1B7F5C'))
tg.freeze_panes=tg.cell(HR+1,2)
TGREF=f"'Teammate Games'!$B${HR+1}:${L(1+n)}${HR+n}"
TGHDR=f"'Teammate Games'!$B${HR}:${L(1+n)}${HR}"
TGROW=f"'Teammate Games'!$A${HR+1}:$A${HR+n}"

# ---------- Win % Together ----------
wp=wb.create_sheet('Win % Together')
wp['A3']='Min games'; wp['A3'].font=f_b
wp['B3']=5; wp['B3'].font=f_in; wp['B3'].fill=fill_in; wp['B3'].alignment=ctr; wp['B3'].border=box
wp['C3']='<- input: pairs with fewer games together are left blank. Draws do not count as wins.'; wp['C3'].font=f_s
HW=5
def wp_cell(i,j,r,c):
    g=f"'Teammate Games'!{L(c)}{r-HW+HR}"
    return f'=IF({g}<$B$3,"",SUMPRODUCT(({col(i)}<>"")*({col(i)}={col(j)})*({col(i)}={CODE}))/{g})'
def wp_diag(i,r,c):
    g=f"'Teammate Games'!{L(c)}{r-HW+HR}"
    return f'=SUMPRODUCT(({col(i)}<>"")*({col(i)}={CODE}))/{g}'
rng=matrix(wp,HW,'Win % when playing on the same team','Share of games together that the pair won. Green = wins more than half, red = wins less. Grey diagonal = that player\'s overall win %.',wp_cell,wp_diag,'0%')
wp.conditional_formatting.add(rng,ColorScaleRule(start_type='num',start_value=0,start_color='F8696B',mid_type='num',mid_value=0.5,mid_color='FFFFFF',end_type='num',end_value=1,end_color='63BE7B'))
wp.freeze_panes=wp.cell(HW+1,2)

# ---------- Pairs ----------
co=collections.Counter();wi=collections.Counter();dr=collections.Counter()
for m in d:
    w=m['result']['winner']
    for team,side in ((m['whites'],'Whites'),(m['colours'],'Colours')):
        for a,b in itertools.combinations(sorted(team),2):
            co[(a,b)]+=1
            if w=='Draw': dr[(a,b)]+=1
            elif w==side: wi[(a,b)]+=1
pairs=list(co)
def key(p): 
    g=co[p]; return (0 if g>=5 else 1, -(wi[p]/g) if g>=5 else 0, -g, p)
pairs.sort(key=key)
pr=wb.create_sheet('Pairs')
pr['A1']='Every pair of teammates: record and win %'; pr['A1'].font=f_t
pr['A2']='All pairs who have shared a team at least once. Sorted by win % for pairs with 5+ games together, then the rest by games. Filter or re-sort with the header arrows.'; pr['A2'].font=f_s
hd=['Player A','Player B','Games together','Wins','Draws','Losses','Win %']
for c,h in enumerate(hd,1):
    x=pr.cell(4,c,h); x.font=f_h; x.fill=fill_h; x.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
prow={}
for k,(a,b) in enumerate(pairs):
    r=5+k; prow[(a,b)]=r
    A=f'INDEX({MDR},0,MATCH($A{r},{HDR},0))'; B=f'INDEX({MDR},0,MATCH($B{r},{HDR},0))'
    pr.cell(r,1,a); pr.cell(r,2,b)
    pr.cell(r,3,f'=SUMPRODUCT(({A}<>"")*({A}={B}))')
    pr.cell(r,4,f'=SUMPRODUCT(({A}<>"")*({A}={B})*({A}={CODE}))')
    pr.cell(r,5,f'=SUMPRODUCT(({A}<>"")*({A}={B})*({CODE}="D"))')
    pr.cell(r,6,f'=C{r}-D{r}-E{r}')
    pr.cell(r,7,f'=IF(C{r}=0,"",D{r}/C{r})').number_format='0%'
    for c in range(1,8):
        x=pr.cell(r,c); x.font=f_n; x.border=box
        if c>2: x.alignment=ctr
lastp=4+len(pairs)
pr.auto_filter.ref=f'A4:G{lastp}'; pr.freeze_panes='A5'
for c,w in zip('ABCDEFG',[14,14,12,8,8,8,9]): pr.column_dimensions[c].width=w
pr.conditional_formatting.add(f'G5:G{lastp}',ColorScaleRule(start_type='num',start_value=0,start_color='F8696B',mid_type='num',mid_value=0.5,mid_color='FFFFFF',end_type='num',end_value=1,end_color='63BE7B'))

# ---------- Best & Worst ----------
bw=wb.create_sheet('Best & Worst Pairs')
bw['A1']='Best and worst pairs by win %'; bw['A1'].font=f_t
bw['A2']='Pairs with at least 8 games together. Values link to the Pairs sheet.'; bw['A2'].font=f_s
elig=[p for p in pairs if co[p]>=8]
ks=lambda p:(-(wi[p]/co[p]),-co[p],p)
best=sorted(elig,key=ks)[:10]; worst=sorted(elig,key=lambda p:(wi[p]/co[p],-co[p],p))[:10]
def block(c0,title,lst):
    bw.cell(4,c0,title).font=f_b
    for k,h in enumerate(['Pair','Games','Win %']):
        x=bw.cell(5,c0+k,h); x.font=f_h; x.fill=fill_h; x.alignment=ctr
    for k,p in enumerate(lst):
        r=6+k; pr_r=prow[p]
        bw.cell(r,c0,f'=Pairs!A{pr_r}&" & "&Pairs!B{pr_r}')
        bw.cell(r,c0+1,f'=Pairs!C{pr_r}')
        bw.cell(r,c0+2,f'=Pairs!G{pr_r}').number_format='0%'
        for c in range(c0,c0+3):
            x=bw.cell(r,c); x.font=f_n; x.border=box
            if c>c0: x.alignment=ctr
    bw.column_dimensions[L(c0)].width=24; bw.column_dimensions[L(c0+1)].width=8; bw.column_dimensions[L(c0+2)].width=8
block(1,'Highest win %',best); block(5,'Lowest win %',worst)
bw.column_dimensions['D'].width=3
def chart(c0,title,anchor,color):
    ch=BarChart(); ch.type='bar'; ch.title=title; ch.style=10
    ch.add_data(Reference(bw,min_col=c0+2,min_row=5,max_row=15),titles_from_data=True)
    ch.set_categories(Reference(bw,min_col=c0,min_row=6,max_row=15))
    ch.legend=None; ch.roundedCorners=False
    ch.x_axis.scaling.orientation='maxMin'; ch.y_axis.scaling.min=0; ch.y_axis.scaling.max=1
    ch.y_axis.number_format='0%'; ch.y_axis.majorGridlines=None
    ch.x_axis.delete=False; ch.y_axis.delete=False
    ch.title.overlay=False
    ch.series[0].graphicalProperties.solidFill=color
    ch.height=9; ch.width=15
    bw.add_chart(ch,anchor)
chart(1,'Highest win % together','A18','2E8B57'); chart(5,'Lowest win % together','F18','C0504D')

# ---------- Summary ----------
sm=wb.create_sheet('Summary',0)
sm['A1']='Tuesday football 2026: who plays with whom'; sm['A1'].font=f_t
sm['A2']='Built from the WhatsApp team sheets: 44 matches, final teams after substitutions.'; sm['A2'].font=f_s
reg=[p for p in players if G[p]>=15]
rp=[tuple(sorted(x)) for x in itertools.combinations(reg,2)]
top=sorted(rp,key=lambda p:(-co[p],p))[:10]
low=sorted(rp,key=lambda p:(co[p],p))[:10]
def sblock(c0,title,lst):
    sm.cell(4,c0,title).font=f_b
    for k,h in enumerate(['Player A','Player B','Games together']):
        x=sm.cell(5,c0+k,h); x.font=f_h; x.fill=fill_h; x.alignment=ctr
    for k,(a,b) in enumerate(lst):
        r=6+k
        sm.cell(r,c0,a); sm.cell(r,c0+1,b)
        sm.cell(r,c0+2,f'=INDEX({TGREF},MATCH({L(c0)}{r},{TGROW},0),MATCH({L(c0+1)}{r},{TGHDR},0))')
        for c in range(c0,c0+3):
            x=sm.cell(r,c); x.font=f_n; x.border=box
            if c==c0+2: x.alignment=ctr
sblock(1,'Most often teammates',top); sblock(5,'Least often teammates (regulars)',low)
for c,w in zip('ABCDEFGH',[14,14,15,3,14,14,15,3]): sm.column_dimensions[c].width=w
notes=['Notes',
 'Regulars = players with 15 or more games. Pairs involving occasional players are left out of the lists above, but they are all in the matrices and the Pairs sheet.',
 'Teammate Games: heat map of games on the same team. Win % Together: heat map of the share of those games the pair won (change the minimum games in cell B3).',
 'Win % counts only outright wins; a draw is not a win. Win % = wins / games together.',
 '10 matches had no result in the chat. Their winners were inferred from the final season table (flagged on Match Data), so win % for pairs in those games carries some uncertainty.',
 '"Matt new" (1 game) is kept separate from Matt. The 15 Dec match is not included because the chat export ends on 12 Dec.',
 'All counts are formulas that read from the Match Data sheet. Edit a team or result there and everything updates.']
for k,t in enumerate(notes):
    x=sm.cell(18+k,1,t); x.font=f_b if k==0 else f_n
    if k: x.alignment=Alignment(wrap_text=True,vertical='top'); sm.merge_cells(start_row=18+k,start_column=1,end_row=18+k,end_column=7); sm.row_dimensions[18+k].height=42
out=ROOT/'dist'/'exports'/'player-combinations-2026.xlsx'
out.parent.mkdir(parents=True,exist_ok=True)
wb.save(out)
print('wrote',out,'(formulas have no stored values: recalculate in Excel or LibreOffice before use)')
print(len(pairs),best,worst,sep='\n')
