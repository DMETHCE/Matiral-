import sys, openpyxl, collections, datetime as dt
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
DET, TRK, REP, OUT1, OUT2 = sys.argv[1:6]
START = dt.datetime(2026,1,1); FIX1 = dt.datetime(2026,4,15); FIX2 = dt.datetime(2026,12,1)
def load(p):
    ws = openpyxl.load_workbook(p, read_only=True, data_only=True).worksheets[0]
    rows = list(ws.iter_rows(values_only=True)); return list(rows[0]), rows[1:]
hD, D = load(DET); hT, T = load(TRK); hR, R = load(REP)
def s(x): return '' if x is None else str(x).strip()
def num(x):
    try: return float(x or 0)
    except: return 0.0
Tm = {s(r[0]).lstrip('0'): r for r in T}; Rm = {}
for r in R: Rm.setdefault(s(r[2]).lstrip('0'), r)
def band(a): return 'ללא סכום' if a<=0 else '≤10K' if a<=10000 else '10K–50K' if a<=50000 else '50K–100K' if a<=100000 else '>100K'
def period(d):
    if d is None: return 'טרם טופל'
    if d < FIX1: return 'א. 01.01–14.04.2026'
    if d < FIX2: return 'ב. 15.04–30.11.2026'
    return 'ג. מ-01.12.2026'
allrows=[]
for d in D:
    q=s(d[0]).lstrip('0'); r=Rm.get(q); t=Tm.get(q); amt=num(r[22]) if r else 0.0
    if amt<=0: amt=num(d[6])
    date=d[1] if isinstance(d[1],dt.datetime) else None
    if date is not None and date < START: continue            # ---- הסינון: מ-01.01.2026 ----
    rd = r[17] if r and isinstance(r[17], dt.datetime) else None
    allrows.append(dict(q=q, date=date, rdate=rd, amt=amt, band=band(amt), mon=s(d[25])=='X', extra=s(d[29])=='X', bukrs=s(d[23]), numer=s(d[24]),
        cs=(s(d[27])=='X' or num(d[26])>0), cs_mon=s(d[27])=='X', cs_num=int(num(d[26])), proc_inv=s(d[17])!='', proc_gr=s(d[9])!='',
        inv_status=s(r[11]) if r else '', rep_inv=s(r[13]) if r else '', user_status=s(r[3]) if r else '', vendor=s(r[5]) if r else '',
        our=s(t[1]) if t else '(לא בטבלה)', our_txt=s(t[2]) if t else '', our_inv=s(t[6])!='' if t else False, our_paid=s(t[12])=='X' if t else False,
        rev=s(t[15])=='X' if t else False, stgrd=s(t[16]) if t else ''))
cs=[r for r in allrows if r['cs']]; rows=[r for r in allrows if not r['cs']]; N=len(rows); C=collections.Counter
und=[r for r in rows if r['date'] is None]; bug=[r for r in rows if r['date'] and r['date']>=FIX1 and r['amt']>10000 and r['mon']]; passed=sum(r['proc_inv'] for r in rows)
print("2026+: all", len(allrows), "cs", len(cs), "main", N, "passed", passed, ">10K", sum(r['amt']>10000 for r in rows), "bug", len(bug), "undated", len(und))
# ================= workbook helpers =================
F="Arial"; thin=Side(style="thin",color="BFBFBF"); B=Border(left=thin,right=thin,top=thin,bottom=thin)
H=PatternFill("solid",fgColor="1F3864"); HF=Font(name=F,bold=True,color="FFFFFF",size=11); CSF=PatternFill("solid",fgColor="7030A0")
FILL={'שגיאה':PatternFill("solid",fgColor="F8CBAD"),'תקין':PatternFill("solid",fgColor="E2EFDA"),'לבדיקה':PatternFill("solid",fgColor="FFF2CC"),'טרם טופל':PatternFill("solid",fgColor="D9E1F2")}
def sheet(wb, title, headers, data, widths, note=None, color_col=None, hfill=H):
    ws=wb.create_sheet(title); ws.sheet_view.rightToLeft=True; r0=1
    if note: ws.cell(row=1,column=1,value=note).font=Font(name=F,bold=True,size=12); r0=3
    for c,h in enumerate(headers,1):
        x=ws.cell(row=r0,column=c,value=h); x.fill=hfill; x.font=HF; x.border=B; x.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)
    for i,row in enumerate(data, r0+1):
        for c,v in enumerate(row,1):
            x=ws.cell(row=i,column=c,value=v); x.font=Font(name=F,size=10); x.border=B
            x.alignment=Alignment(horizontal="center" if isinstance(v,(int,float,dt.date)) and not isinstance(v,bool) else "right", vertical="top", wrap_text=True)
            if isinstance(v,(int,float)) and not isinstance(v,bool): x.number_format='#,##0'
            if color_col is not None and c==color_col+1 and v in FILL: x.fill=FILL[v]
    for i,w in enumerate(widths,1): ws.column_dimensions[get_column_letter(i)].width=w
    ws.freeze_panes=ws.cell(row=r0+1,column=1)
    if data: ws.auto_filter.ref=f"A{r0}:{get_column_letter(len(headers))}{r0+len(data)}"
    return ws
# ================= FILE 1: full analysis 2026 =================
wb=openpyxl.Workbook(); wb.remove(wb.active)
sheet(wb,"0 מסלול שירותי מחשוב", ["סט","CS monitor = X","CS נומרטור","תאריך רישום","סכום (דוח)","טווח","קוד חברה","תאריך מסמך בדוח","סטטוס חשבונית בדוח","סטטוס אצלנו"],
      [[r['q'],'X' if r['cs_mon'] else '',r['cs_num'],r['date'].date() if r['date'] else None,r['amt'],r['band'],r['bukrs'],r['rdate'].date() if r['rdate'] else None,r['inv_status'],r['our']] for r in sorted(cs,key=lambda r:(not r['cs_mon'],r['bukrs'],r['cs_num']))],
      [12,12,10,13,13,10,9,15,17,10], hfill=CSF, note=f"מסלול נפרד — computer service: {len(cs)} סטים. מוצאים מכל יתר הגיליונות.")
summary=[
 ["רשומות ב-GRPO_DET מ-01.01.2026 (כולל טרם טופלו)", len(allrows), "סינון לפי תאריך הרישום; סטים ללא תאריך נכללים"],
 ["  פחות: מסלול שירותי מחשוב (גיליון 0)", -len(cs), ""],
 ["= סטים במסלול הירוק / בקרה מפצה", N, ""],
 ["  מתוכם עד 10,000 ₪", sum(r['band']=='≤10K' for r in rows), ""],
 ["  מתוכם מעל 10,000 ₪", sum(r['amt']>10000 for r in rows), "10K–50K: %d · 50K–100K: %d · >100K: %d"%(sum(r['band']=='10K–50K' for r in rows),sum(r['band']=='50K–100K' for r in rows),sum(r['band']=='>100K' for r in rows))],
 ["עברו במסלול הירוק (חשבונית אוטומטית)", passed, "כולם עד 10,000 ₪"],
 ["נרשמו בלבד — בקרה מפצה / טיפול ידני", N-passed, ""],
 ["סומנו MONITOR_INDICATOR = X", sum(r['mon'] for r in rows), ""],
 ["סומנו EXTRA_VLUE_IND = X", sum(r['extra'] for r in rows), "קיים מ-15.04.2026"],
 ["התקלה: >10K עם MONITOR במקום EXTRA (15.04–30.11.2026)", len(bug), "אחרי התיקון 01.12.2026 — אפס"],
 ["טרם טופלו (ללא תאריך/סימון)", len(und), ""],
 ["נדחו (דוח ספק 'נדחה' או סטטוס 01/02/03/06)", sum(r['user_status']=='נדחה' or r['our'] in ('01','02','03','06') for r in rows), ""],
 ["בוטלו / סטורנו (IsReversed או חשבונית בוטלה/נמחק)", sum(r['rev'] or r['inv_status'] in ('בוטלה','נמחק') for r in rows), ""],
 ["", "", ""],
 ["בדוח ספק — עם חשבונית לוגיסטית", sum(bool(r['rep_inv']) for r in rows), ""],
 ["בדוח ספק — 'שולמה'", sum(r['inv_status']=='שולמה' for r in rows), ""],
 ["בטבלה שלנו — עם חשבונית", sum(r['our_inv'] for r in rows), ""],
 ["בטבלה שלנו — שולם", sum(r['our_paid'] for r in rows), ""],
 ["בטבלה שלנו — סטטוס 07", sum(r['our']=='07' for r in rows), ""],
 ["  מתוכם 'שולמה' בדוח", sum(r['our']=='07' and r['inv_status']=='שולמה' for r in rows), "הפער — נסגר ב-/ILG/IMMGreenStatus"],
]
sheet(wb,"1 סיכום", ["מדד","מספר","הערה"], summary, [60,12,46], note="ניתוח המסלול הירוק — מ-01.01.2026 עד 06.12.2026 — ללא שירותי מחשוב")
tab=collections.defaultdict(C)
for r in rows:
    k=r['date'].strftime('%Y-%m') if r['date'] else 'טרם טופל'
    tab[k]['total']+=1; tab[k]['passed']+=r['proc_inv']; tab[k]['le10']+= r['band']=='≤10K'; tab[k]['gt10']+= r['amt']>10000; tab[k]['mon']+=r['mon']; tab[k]['extra']+=r['extra']; tab[k]['bug']+=(r['date'] is not None and r['date']>=FIX1 and r['amt']>10000 and r['mon'])
sheet(wb,"2 לפי חודש", ["חודש רישום","סה\"כ","עברו (אוטומטי)","נרשמו בלבד","עד 10K","מעל 10K","MONITOR=X","EXTRA=X","תקלה"],
      [[k,v['total'],v['passed'],v['total']-v['passed'],v['le10'],v['gt10'],v['mon'],v['extra'],v['bug']] for k,v in sorted(tab.items())], [14,10,14,12,10,10,12,10,10])
tab2=collections.defaultdict(C)
for r in rows:
    flag='MONITOR' if r['mon'] else 'EXTRA' if r['extra'] else 'ללא סימון'; k=(period(r['date']),r['band']); tab2[k][flag]+=1; tab2[k]['passed']+=r['proc_inv']
sheet(wb,"3 סכום x תקופה", ["תקופה","טווח סכום","סטים","MONITOR=X","EXTRA=X","ללא סימון","עברו (אוטומטי)"],
      [[p,b,sum(v for k,v in c.items() if k!='passed'),c['MONITOR'],c['EXTRA'],c['ללא סימון'],c['passed']] for (p,b),c in sorted(tab2.items())], [24,12,10,12,10,12,16])
tab3=collections.defaultdict(C)
for r in rows: tab3[r['inv_status'] or '(ריק)'][r['our']]+=1
sts=['01','02','03','04','05','06','07','99','(לא בטבלה)']
sheet(wb,"4 דוח מול הטבלה שלנו", ["סטטוס חשבונית בדוח","סה\"כ"]+sts, [[k,sum(v.values())]+[v.get(x,0) for x in sts] for k,v in sorted(tab3.items(), key=lambda kv:-sum(kv[1].values()))], [20,10]+[8]*len(sts))
sheet(wb,"5 כל הסטים", ["סט","תאריך רישום","סכום (דוח)","טווח","MONITOR","EXTRA","חשבונית אוטומטית","חשבונית בדוח","סטטוס חשבונית בדוח","סטטוס אצלנו","תיאור","קוד חברה"],
      [[r['q'], r['date'].date() if r['date'] else None, r['amt'], r['band'], 'X' if r['mon'] else '', 'X' if r['extra'] else '', 'X' if r['proc_inv'] else '', r['rep_inv'], r['inv_status'], r['our'], r['our_txt'], r['bukrs']] for r in sorted(rows,key=lambda r:(r['date'] or dt.datetime(2100,1,1)))],
      [12,13,13,10,9,8,12,13,16,9,30,9])
wb.save(OUT1)
# ================= FILE 2: >10K =================
def verdict(r):
    d=r['date']; mon=r['mon']; extra=r['extra']; amt=r['amt']
    if d is None: return 'טרם טופל','טרם טופל','הסט הגיע וטרם בוצעה בו פעולה (אין תאריך/סימון)'
    if d<FIX1:
        if amt>50000: return 'עד 14.04.2026','שגיאה','נרשם מחוץ לטווח (התקרה הייתה 50,000)'
        if mon: return 'עד 14.04.2026','תקין','סומן לבקרה מפצה - לפי כלל 50,000 שהיה בתוקף'
        return 'עד 14.04.2026','לבדיקה','בטווח אך ללא סימון'
    if d<FIX2:
        if mon: return '15.04–30.11.2026','שגיאה','סומן MONITOR במקום EXTRA - נספר בנומרטור בטעות (התקלה)'
        if extra: return '15.04–30.11.2026','תקין','סומן EXTRA - חריגת סכום'
        return '15.04–30.11.2026','לבדיקה','ללא סימון'
    if extra: return 'מ-01.12.2026 (אחרי התיקון)','תקין','סומן EXTRA - חריגת סכום'
    if mon: return 'מ-01.12.2026 (אחרי התיקון)','שגיאה','סומן MONITOR אחרי התיקון'
    return 'מ-01.12.2026 (אחרי התיקון)','לבדיקה','ללא סימון'
gt10=[r for r in rows if r['amt']>10000]; gt50=[r for r in rows if r['amt']>50000]
out=[]
for r in gt10:
    per,res,why=verdict(r)
    out.append([r['q'], r['date'].date() if r['date'] else None, r['amt'], '10,000–50,000' if r['amt']<=50000 else '50,000–100,000' if r['amt']<=100000 else 'מעל 100,000', r['bukrs'], 'X' if r['mon'] else '', 'X' if r['extra'] else '', per, res, why, r['inv_status'], r['rep_inv'], (r['our']+' '+r['our_txt']).strip(), r['rdate'].date() if r['rdate'] else None])
order={'שגיאה':0,'לבדיקה':1,'תקין':2,'טרם טופל':3}; out.sort(key=lambda x:(order[x[8]], x[1] or dt.date(1900,1,1)))
wb=openpyxl.Workbook(); wb.remove(wb.active)
tabp=collections.defaultdict(C); tabw=collections.defaultdict(C)
for x in out: tabp[x[7]][x[8]]+=1; tabw[x[9]][x[8]]+=1
pers=['עד 14.04.2026','15.04–30.11.2026','מ-01.12.2026 (אחרי התיקון)','טרם טופל']
sum1=[[p,tabp[p]['תקין'],tabp[p]['שגיאה'],tabp[p]['לבדיקה'],tabp[p]['טרם טופל'],sum(tabp[p].values())] for p in pers]
sum1.append(['סה"כ']+[sum(x[8]==k for x in out) for k in ['תקין','שגיאה','לבדיקה','טרם טופל']]+[len(out)])
ws=sheet(wb,"סיכום", ["תקופה","תקין","שגיאה","לבדיקה","טרם טופל","סה\"כ"], sum1, [30,10,10,10,11,10], note=f"סטים מעל 10,000 ₪ במסלול הירוק מ-01.01.2026: {len(out)} (ללא שירותי מחשוב)")
r0=ws.max_row+2; ws.cell(row=r0,column=1,value="לפי סיבה").font=Font(name=F,bold=True,size=12); r0+=1
for c,h in enumerate(["הסיבה","תוצאה","סטים"],1):
    x=ws.cell(row=r0,column=c,value=h); x.fill=H; x.font=HF; x.border=B
for why,cnt in sorted(tabw.items(), key=lambda kv:-sum(kv[1].values())):
    r0+=1; res=next(iter(cnt))
    for c,v in enumerate([why,res,sum(cnt.values())],1):
        x=ws.cell(row=r0,column=c,value=v); x.font=Font(name=F,size=10); x.border=B; x.alignment=Alignment(horizontal="right",wrap_text=True)
        if c==2 and v in FILL: x.fill=FILL[v]
ws.column_dimensions['A'].width=60
sheet(wb,"כל הסטים מעל 10K", ["סט","תאריך רישום","סכום ₪","טווח","קוד חברה","MONITOR","EXTRA","תקופה","תוצאה","הסבר","סטטוס חשבונית (דוח ספק)","חשבונית לוגיסטית","הסטטוס שלנו","תאריך מסמך (דוח ספק)"],
      out, [12,13,12,15,9,9,8,22,10,50,16,14,30,14], color_col=8, note="אדום = שגיאה · ירוק = תקין · צהוב = לבדיקה · כחול = טרם טופל")
def rejected(r): return r['user_status']=='נדחה' or r['our'] in ('01','02','03','06')
def reversed_(r): return r['rev'] or r['inv_status'] in ('בוטלה','נמחק')
def row(r): return [r['q'], r['date'].date() if r['date'] else None, r['amt'], r['bukrs'], r['vendor'], r['user_status'], r['inv_status'], (r['our']+' '+r['our_txt']).strip(), 'X' if r['rev'] else '', r['stgrd']]
hdr=["סט","תאריך רישום","סכום ₪","קוד חברה","ספק","סטטוס סט (דוח ספק)","סטטוס חשבונית (דוח ספק)","הסטטוס שלנו","סטורנו אצלנו","סיבת סטורנו"]; W=[12,13,12,9,28,18,18,30,10,10]
summ=[[name,len(pop),sum(rejected(r) for r in pop),sum(r['user_status']=='נדחה' for r in pop),sum(reversed_(r) for r in pop),sum(r['rev'] for r in pop),sum(r['inv_status']=='שולמה' for r in pop)] for name,pop in [("כל המסלול הירוק 2026",rows),("מעל 10,000",gt10),("מעל 50,000",gt50)]]
sheet(wb,"נדחו-סטורנו-50K", ["אוכלוסייה","סטים","נדחו (כל סוג)","  מתוכם 'נדחה' בדוח ספק","בוטלו/סטורנו (כל סוג)","  מתוכם סטורנו פיננסי אצלנו","שולמו (דוח ספק)"], summ, [22,10,14,18,18,20,14],
      note="נדחו = 'נדחה' בדוח ספק או סטטוס 01/02/03/06 · בוטלו = IsReversed או חשבונית 'בוטלה'/'נמחק'")
sheet(wb,"מעל 50K - רשימה", hdr, [row(r) for r in sorted(gt50,key=lambda r:-r['amt'])], W, note=f"{len(gt50)} סטים מעל 50,000 ₪")
sheet(wb,"נדחו - רשימה", hdr, [row(r) for r in sorted(gt10,key=lambda r:-r['amt']) if rejected(r)], W, note="סטים מעל 10,000 ₪ שנדחו")
sheet(wb,"סטורנו - רשימה", hdr, [row(r) for r in sorted(gt10,key=lambda r:-r['amt']) if reversed_(r)], W, note="סטים מעל 10,000 ₪ שבוטלו / סטורנו")
wb.save(OUT2)
print(">10K:", len(out), C(x[8] for x in out)); print("summ:", summ)
