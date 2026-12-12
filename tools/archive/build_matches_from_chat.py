"""ARCHIVED. Not maintained.
This script holds the 44 hand-checked teams and results that were typed from the chat.
The same data now lives in data/seasons/2026/matches.json. Kept only as a record of the manual work.
It writes ../data/rebuilt_from_build_script.json relative to the folder it runs in."""
import json
A=dict(T="Tony",Ca="Carl",Mi="Mitch",Jo="Joe",Sh="Shrav",Ia="Ian",JC="Jon C",Co="Colin",TW="Tom W",JG="Jon G",AW="Alex W",PB="Paul B",Du="Duncan",Sa="Sam",AP="Alex P",Ja="James",Ch="Chris",Ma="Matt",St="Ste",Aa="Aaron",Ki="Kieran",TH="Tom H",PG="Paul G",Mk="Mark",MN="Matt new")
def t(s): return [A[x] for x in s.split()]
# (sheet_date, match_date, whites, colours, winner, ws, cs, raw_text, notes)
M=[
("2026-01-09","2026-01-13","T Ca Mi Jo Sh Ia","JC Co TW JG AW PB",None,None,None,None,None),
("2026-01-16","2026-01-20","T Co Sh TW Sa Mi","JC Ca Ia Du Jo JG","Whites",15,13,"15 -13 win whites scraped home.",None),
("2026-01-26","2026-01-27","T PB Ca Jo JG AW","JC Sh Co Mi TW Du","Colours",None,None,"Colours scraped home a stuffy win.",None),
("2026-02-03","2026-02-03","T JG AP Ja Sh Ch","Ca TW Du Mi AW Ma",None,None,None,None,"Teams were 6 v 5 until Matt stepped in to make 6 v 6."),
("2026-02-09","2026-02-10","T Ca TW JG Jo Du","PB Co Mi AW St AP","Colours",5,7,"Good close game  7-5 colours ..thanks for retrieving balls Tom",None),
("2026-02-16","2026-02-17","T Ca Mi JG Jo Ma","Sh Co TW AW St Ch","Colours",2,8,"Sorry rubbish teams tonight.  Colours won in a canter 8-2",None),
("2026-02-20","2026-02-24","T Jo AW TW Mi JG","JC Ca Co Du Ma Sh","Colours",6,10,"Great game until last 5 minutes.  Went from 6 all to 10-6 to the colours.",None),
("2026-02-27","2026-03-03","T Sh St Ca AW Ma","PB Ch Jo Co JG TW",None,None,None,None,None),
("2026-03-06","2026-03-10","T Ki Ca St TW Mi","JC Sh Co JG AP Ch","Whites",4,3,"Closest ever game. Whites scraped a 4-3:win.",None),
("2026-03-13","2026-03-17","T Co JG Ma AW Mi","JC Ca Jo Sh TW St",None,None,None,None,None),
("2026-03-23","2026-03-24","T Ca Jo TW Sh Mi","JC Co JG Du Ma AW","Colours",4,8,"Another nail biter 8-4 to the lucky colours.",None),
("2026-03-30","2026-03-31","T Co Ma Sh AP Jo","JC Ca Ia Mi Aa AW",None,None,None,None,"Revised on the day: Ian replaced Tom W (dropped out); Matt and Mitch swapped sides."),
("2026-04-07","2026-04-07","T Ca St Aa Ma TH","Ia Co Mi TW Sh AW","Whites",11,9,"Close game 11 9 to team whites. Claiming late win.","Revised sides on the day after Joe dropped out and Ian came in."),
("2026-04-13","2026-04-14","AP Ca TW Mi Jo TH","JC Co Ma Aa AW St","Whites",8,6,"So whites won 8-6",None),
("2026-04-27","2026-04-28","T PB Co JG Aa Ma","JC Ia Jo AW AP TW",None,None,None,None,None),
("2026-05-05","2026-05-05","JC T Mi Du Ma AP","Co TW Aa JG Ja",None,None,None,None,"6 v 5."),
("2026-05-12","2026-05-12","T St Jo PB AP Du","JC Co JG Ia Ma Aa",None,None,None,None,None),
("2026-06-01","2026-06-02","T St Jo TW Ma Mi","JC Co JG AW PB Ja",None,None,None,None,None),
("2026-06-05","2026-06-09","T Ca TW Jo Mi JG","JC Co Ma AW Du AP","Colours",11,12,"Close 12-11 win to the colours.",None),
("2026-06-15","2026-06-16","T Co Mi AP TH Aa","JC Ca Ma JG AW St","Draw",None,None,"Very close draw good game",None),
("2026-06-23","2026-06-23","T Ca Mi TH Jo Aa","AP Co Ma TW JG AW","Whites",11,10,"In too good close game 11-10 to the whites",None),
("2026-06-30","2026-06-30","T Co Jo Ma TH Mi","JC Ca AW JG St TW","Whites",12,8,"12 8 win to the whites.",None),
("2026-07-07","2026-07-07","T Ca Jo St TW AP","JC Co AW TH Ma JG","Colours",8,10,"Close game 8 all until 2 late Argentinian type goals. 10 - 8 to the colours",None),
("2026-07-10","2026-07-14","T Ca AW Mi Ma St","Sh Co JG Aa TW TH","Whites",8,7,"Another close one 8-7 to the whites..",None),
("2026-07-21","2026-07-21","T Co TW PB JG Aa","JC Ca Ma Sh AP AW","Colours",None,None,"Colours win table out tomorrow",None),
("2026-07-26","2026-07-28","T Ca AP Ma Jo Aa","Sh Co PB TW St JG",None,None,None,None,None),
("2026-07-31","2026-08-04","T Co TW AP Aa PG","PB TH Du JG AW Sh","Draw",7,7,"Close 7-7 draw in a deluge ..",None),
("2026-08-09","2026-08-11","T Ca Mi Aa TH Jo","JC Co JG AW TW St","Draw",7,7,"Players in next week pls. After a 7-7 draw again last night",None),
("2026-08-18","2026-08-18","T Co TW Mi Sh Jo","JC Ca Ma Du Aa AW","Whites",12,9,"Close 12-9 whites win",None),
("2026-08-25","2026-08-25","T Ca TW Mi Jo Aa","JC Co Ma Du AW Sh","Colours",8,12,"Close game colours stormed ahead last 15 mins to seal 12 -8 victory.",None),
("2026-09-01","2026-09-01","T Ca MN Jo Ma TH","JC Co PG St PB AW","Whites",11,8,"11-8 to a rare whites win.",None),
("2026-09-07","2026-09-08","T PB Co Mi PG AW","JC Sh Ca St JG Jo","Colours",5,10,"10-5 colours win.  Super sub edged it","Ste replaced Aaron (who couldn't get there in time) on the day."),
("2026-09-14","2026-09-15","T Ca Sh PG TH Ma","JC Co PB AP Aa JG","Whites",15,10,"Whites 15 - 10 win",None),
("2026-09-21","2026-09-22","T Co St PB Ma Aa","JC Ca Jo Sh TW AW","Whites",12,9,"12 - 9 whites win.",None),
("2026-09-28","2026-09-29","T Co AW AP Aa TW","PB Ca Jo Sh JG Ma","Colours",9,11,"Close game colours pinched it late 11-9.",None),
("2026-10-06","2026-10-06","T Ca Ma St Aa AP JG","JC Co TW Jo AW Sh PG","Draw",6,6,"Strange game ended up 6 all.","7 a side."),
("2026-10-10","2026-10-13","T Co Jo TW AP Aa","JC Ca St Ma Sh JG","Colours",3,5,"5-3 colours win. Low scoring game.",None),
("2026-10-20","2026-10-20","T Ca Ma AP Jo","JC Co JG PG AW","Whites",13,11,"Whites nicked it 13-11 late on.","5 a side."),
("2026-10-26","2026-10-27","T Co AW Ma Du","Mk St Jo TW PG","Draw",9,9,"Close 9-9 draw last night.","5 a side. Mark replaced Paul B (dropped out) on colours."),
("2026-11-02","2026-11-03","T TW Ca PG Jo Du","JC Ma Co AP AW JG","Colours",9,10,"10-9 to colours.",None),
("2026-11-10","2026-11-10","T Co St Ma TH Mi","AP Ca Jo TW AW JG","Colours",9,13,"13-9 to colours",None),
("2026-11-16","2026-11-17","T Co TH Aa PG AW","JC Ca Jo TW AP JG","Colours",9,11,"11-9 win to the colours.",None),
("2026-12-01","2026-12-01","T Aa TH PG Ma Sh JG","JC Co Ca Jo AP AW","Colours",5,16,"Total performance by the 6 v the 7 Destroyed 16-5","6 v 7 (Tom W and Duncan dropped out on the day); Alex W moved to colours and Aaron to whites."),
("2026-12-07","2026-12-08","Sh Ca Jo TH Ma T","JC Co AW St AP Mk","Whites",12,10,"12-10 to whites...","Tony and Mark were added on the day, 6 a side."),
]
out=[]
for sd,md,w,c,win,ws,cs,raw,note in M:
    d={"team_sheet_date":sd,"match_date":md,"whites":t(w),"colours":t(c),
       "result":None if win is None else {"winner":win,"whites_score":ws,"colours_score":cs,"raw_text":raw}}
    if note: d["notes"]=note
    out.append(d)
json.dump(out,open('../data/rebuilt_from_build_script.json','w'),indent=4,ensure_ascii=False)
print(len(out))
