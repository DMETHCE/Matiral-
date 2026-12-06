import sys, openpyxl, collections, datetime as dt, re
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
DET, TRK, REP, OUT = sys.argv[1:5]
MAN = sys.argv[5] if len(sys.argv)>5 else None
manual={}
if MAN:
    for ln in open(MAN,encoding='utf-8').read().splitlines()[1:]:
        a=ln.split('\t'); manual[a[0]]=a[1]
CUT=dt.datetime(2026,5,14)
START=dt.datetime(2026,1,1)
def load(p):
    ws=openpyxl.load_workbook(p, read_only=True, data_only=True).worksheets[0]
    rows=list(ws.iter_rows(values_only=True)); return rows[1:]
D,T,R=load(DET),load(TRK),load(REP)
def s(x): return '' if x is None else str(x).strip()
def num(x):
    try: return float(x or 0)
    except: return 0.0
def d(x): return x.date() if isinstance(x,dt.datetime) else None
Tm={s(r[0]).lstrip('0'):r for r in T}; Rm={}
for r in R: Rm.setdefault(s(r[2]).lstrip('0'), r)
# all 2026 rows (any amount) -> CS vendor list from the whole population
allrows=[]
for x in D:
    q=s(x[0]).lstrip('0'); r=Rm.get(q); date=x[1] if isinstance(x[1],dt.datetime) else None
    if date and date<START: continue
    amt=num(r[22]) if r else 0.0
    if amt<=0: amt=num(x[6])
    allrows.append((q,x,r,Tm.get(q),date,amt))
cs_official={q for q,x,r,t,date,amt in allrows if s(x[27])=='X' or num(x[26])>0}
cs_vendors=collections.Counter(s(r[5]) for q,x,r,t,date,amt in allrows if q in cs_official and r)
it_vendors={s(r[5]) for q,x,r,t,date,amt in allrows if r and manual.get(q)=='שירותי מחשוב'}
ok_vendors={s(r[5]) for q,x,r,t,date,amt in allrows if r and manual.get(q)=='מסלול ירוק רגיל'}-it_vendors
IT_WORDS=r'מחשב|תוכנה|מערכות|טכנולוג|איי\.?טי|אי\.? ?טי|מידע|IT|סיסטמ|דיגיטל|סייבר|תקשורת|מיחשוב|לינק|קונסיסט|מטריקס|פרולוג|מלם|נס א\.ט|קומבלק|לוג-און|א\.מ\.ן'
def it_reason(q,x,r):
    if q in cs_official: return 'מסומן computer service (נומרטור/סמן)'
    v=s(r[5]) if r else ''; txt=(s(r[6])+' '+s(r[10])) if r else ''
    if v and v in it_vendors: return 'ספק שמשה סיווג כמחשוב בבדיקת מעל 10K'
    if v and v in ok_vendors: return ''
    if v and v in cs_vendors: return f'אותו ספק כמו במסלול שירותי המחשוב ({cs_vendors[v]} סטים שם)'
    if re.search(IT_WORDS, v): return 'שם הספק - חברת מחשוב/תוכנה'
    if re.search(r'רישיון|רשיון|תוכנה|מחשוב|שרת|ענן|סייבר|תחזוקת מערכ', txt): return 'תיאור הבקשה - תוכנה/מחשוב'
    return ''
pop=[p for p in allrows if 0<p[5]<=10000]
excluded=[(p,it_reason(p[0],p[1],p[2])) for p in pop]; kept=[p for p,why in excluded if not why]; dropped=[(p,why) for p,why in excluded if why]
def verdict(x,r,t,date):
    inv_st=s(r[11]) if r else ''; set_st=s(r[3]) if r else ''; our=s(t[1]) if t else ''
    if t and s(t[15])=='X' or inv_st in ('בוטלה','נמחק'): return 'סטורנו / בוטל','החשבונית בוטלה או בוצע סטורנו'
    if set_st=='נדחה' or our in ('01','02','03','06'): return 'נדחה','הסט נדחה / הוחזר (דוח ספק או סטטוס 01/02/03/06)'
    if date is None: return 'טרם טופל','אין תאריך רישום ב-GRPO_DET'
    if s(x[17]): return 'עבר אוטומטית','חשבונית נוצרה אוטומטית ב-GRPO_DET'
    if r and s(r[13]): return 'חשבונית ידנית','יש חשבונית בדוח הספק אך לא ב-GRPO_DET (לא נוצרה במסלול האוטומטי)'
    return 'פתוח','אין חשבונית לא ב-GRPO_DET ולא בדוח הספק'
rows=[]
for q,x,r,t,date,amt in kept:
    res,expl=verdict(x,r,t,date)
    rows.append(dict(q=q,res=res,expl=expl,date=d(x[1]),time=(x[2].strftime('%H:%M:%S') if hasattr(x[2],'strftime') else s(x[2])),amt=amt,
        band='עד 1,000' if amt<=1000 else '1,000–5,000' if amt<=5000 else '5,000–10,000',
        bukrs=s(x[23]), numer=s(x[24]), mon='X' if s(x[25])=='X' else '', extra='X' if s(x[29])=='X' else '', pblock=s(x[28]),
        g_mblnr=s(x[9]), g_belnr=s(x[17]), g_gjahr=s(x[18]) if s(x[18]) not in ('0000','') else '', grind=s(x[11]), req=s(x[3]),
        vendor=s(r[5]) if r else '', vnum=s(r[4]) if r else '', po=s(r[1]) if r else '', desc=s(r[6]) if r else '', potxt=s(r[10]) if r else '', requester=s(r[8]) if r else '',
        r_inv=s(r[13]) if r else '', r_vinv=s(r[9]) if r else '', r_invst=s(r[11]) if r else '', r_setst=s(r[3]) if r else '', r_sysst=s(r[0]) if r else '', r_act=s(r[15]) if r else '',
        r_doc=d(r[17]) if r else None, r_vdate=d(r[18]) if r else None, r_actdate=d(r[20]) if r else None, r_due=d(r[21]) if r else None,
        our=(s(t[1])+' '+s(t[2])).strip() if t else '(לא בטבלה)', our_inv=s(t[6]) if t else '', our_paid='X' if t and s(t[12])=='X' else '', our_rev='X' if t and s(t[15])=='X' else '', our_stgrd=s(t[16]) if t else ''))
rows.sort(key=lambda r:(r['date'] or dt.date(2099,1,1), -r['amt']))
C=collections.Counter
print("pop<=10K:",len(pop),"kept:",len(kept),"dropped:",len(dropped)); print("drop reasons:",C(w.split('(')[0].strip() for p,w in dropped)); print("verdicts:",C(r['res'] for r in rows)); print("MONITOR:",sum(1 for r in rows if r['mon']))
# ================= workbook =================
wb=openpyxl.Workbook(); F="Arial"; thin=Side(style="thin",color="BFBFBF"); B=Border(left=thin,right=thin,top=thin,bottom=thin)
H=PatternFill("solid",fgColor="1F3864"); HF=Font(name=F,bold=True,color="FFFFFF",size=10)
VF={'עבר אוטומטית':PatternFill("solid",fgColor="C6EFCE"),'חשבונית ידנית':PatternFill("solid",fgColor="FFEB9C"),'נדחה':PatternFill("solid",fgColor="F8CBAD"),'סטורנו / בוטל':PatternFill("solid",fgColor="FF9999"),'פתוח':PatternFill("solid",fgColor="BDD7EE"),'טרם טופל':PatternFill("solid",fgColor="D9D9D9")}
ws=wb.active; ws.title="סיכום"; ws.sheet_view.rightToLeft=True
def put(r,c,v,bold=False,fill=None,size=10):
    x=ws.cell(row=r,column=c,value=v); x.font=Font(name=F,bold=bold,size=size); x.border=B; x.alignment=Alignment(horizontal="right" if isinstance(v,str) else "center",vertical="top",wrap_text=True)
    if fill: x.fill=fill
    if isinstance(v,(int,float)) and not isinstance(v,bool): x.number_format='#,##0'
    return x
r0=1; put(r0,1,"סטים עד 10,000 ₪ במסלול הירוק הרגיל שנרשמו מ-01.01.2026 (נותני שירותי מחשוב הוסרו מהקובץ)",bold=True,size=12); r0+=2
put(r0,1,"",bold=True,fill=H); put(r0,2,"סטים",bold=True,fill=H).font=HF; put(r0,3,"סכום ₪",bold=True,fill=H).font=HF
def line(label,f,bold=False):
    global r0; r0+=1; sel=[r for r in rows if f(r)]; put(r0,1,label,bold=bold); put(r0,2,len(sel),bold=bold); put(r0,3,round(sum(r['amt'] for r in sel)),bold=bold)
line("סה\"כ במסלול (אחרי הוצאת מחשוב)", lambda r:True, bold=True)
line("  עד 1,000", lambda r:r['band']=='עד 1,000'); line("  1,000–5,000", lambda r:r['band']=='1,000–5,000'); line("  5,000–10,000", lambda r:r['band']=='5,000–10,000')
r0+=1
line("סומנו MONITOR (בקרה מפצה)", lambda r:r['mon']=='X'); line("סומנו EXTRA (חריגת סכום)", lambda r:r['extra']=='X'); line("ללא שום סימון", lambda r:not r['mon'] and not r['extra'])
r0+=2; put(r0,1,"תוצאת המסלול",bold=True,size=11); r0+=1
for c,h in enumerate(["תוצאה","מ-01.01.2026 סה\"כ","  מזה ללא סימון","  מזה סומנו MONITOR","מ-14.05.2026 סה\"כ","  מזה ללא סימון","  מזה סומנו MONITOR"],1): put(r0,c,h,bold=True,fill=H).font=HF
def after(r): return r['date'] is not None and dt.datetime(r['date'].year,r['date'].month,r['date'].day)>=CUT
for k in ['עבר אוטומטית','חשבונית ידנית','סטורנו / בוטל','נדחה','פתוח','טרם טופל','סה"כ']:
    r0+=1; bb=(k=='סה"כ'); f=(lambda r: True) if bb else (lambda r,k=k: r['res']==k)
    put(r0,1,k,bold=bb)
    for base,c0 in ((rows,2),([r for r in rows if after(r)],5)):
        sel=[r for r in base if f(r)]
        put(r0,c0,len(sel),bold=bb); put(r0,c0+1,sum(1 for r in sel if r['mon']!='X'),bold=bb); put(r0,c0+2,sum(1 for r in sel if r['mon']=='X'),bold=bb)
r0+=1; put(r0,1,"'עבר אוטומטית' = חשבונית ב-GRPO_DET · 'חשבונית ידנית' = חשבונית בדוח הספק בלבד · 'נדחה' = דוח ספק 'נדחה' או סטטוס 01/02/03/06 אצלנו · מתחת ל-10K לא אמור להיות סימון EXTRA"); r0+=1
line("עם חשבונית לוגיסטית (דוח ספק)", lambda r:bool(r['r_inv']))
line("שולמו (דוח ספק)", lambda r:r['r_invst']=='שולמה'); line("שולמו אצלנו (IsPaid)", lambda r:r['our_paid']=='X')
line("חסימת תשלום", lambda r:bool(r['pblock']))
line("עם חשבונית בדוח אבל 07 אצלנו", lambda r:bool(r['r_inv']) and r['our'].startswith('07'))
r0+=1
put(r0,1,"הסטטוס שלנו (GP_TRK)",bold=True,size=11); r0+=1
for st,n in sorted(C(r['our'] for r in rows).items()): put(r0,1,st); put(r0,2,n); r0+=1
r0+=1; put(r0,1,"לפי חודש רישום",bold=True,size=11); r0+=1
for m,n in sorted(C(r['date'].strftime('%Y-%m') for r in rows if r['date']).items()): put(r0,1,m); put(r0,2,n); put(r0,3,round(sum(r['amt'] for r in rows if r['date'] and r['date'].strftime('%Y-%m')==m))); r0+=1
r0+=1; put(r0,1,"מה לא בקובץ",bold=True,size=11); r0+=1
put(r0,1,f"{len(dropped)} סטים של נותני שירותי מחשוב הוסרו (סימון computer service, ספקים שמשה סיווג כמחשוב במעל 10K, שם ספק או תיאור בקשה של מחשוב/תוכנה)."); r0+=1
r0+=1; put(r0,1,"הערות",bold=True,size=11); r0+=1
for t in ["הסכום: מדוח הספק; אם חסר - WRBTR מ-GRPO_DET. סט ללא סכום (0) לא נכלל.", "'עבר אוטומטית' = חשבונית נוצרה ב-GRPO_DET. 'חשבונית ידנית' = יש חשבונית בדוח הספק בלבד.", "זיהוי נותני מחשוב: סימון computer service, אותו ספק כמו הסטים המסומנים, שם ספק/תיאור של מחשוב-תוכנה."]:
    put(r0,1,t); r0+=1
for i,w in enumerate([58,16,16,18,16,16,18],1): ws.column_dimensions[get_column_letter(i)].width=w
ws2=wb.create_sheet("נתונים"); ws2.sheet_view.rightToLeft=True
cols=[("סט",'q',11),("תוצאה",'res',14),("הסבר התוצאה",'expl',40),("תאריך רישום במסלול",'date',12),("שעת רישום",'time',9),("סכום ₪",'amt',10),("טווח",'band',12),("קוד חברה",'bukrs',8),("ספק",'vendor',28),("מס' ספק",'vnum',10),("הזמנת רכש",'po',12),("תיאור הבקשה",'desc',30),("טקסט הזמנה",'potxt',34),("דורש",'requester',14),
      ("סמן בקרה מפצה (MONITOR)",'mon',11),("סמן מעל 10K (EXTRA)",'extra',10),("נומרטור",'numer',8),("חסימת תשלום",'pblock',8),
      ("חשבונית אוטומטית (GRPO)",'g_belnr',13),("שנה (GRPO)",'g_gjahr',8),("טובין (GRPO)",'g_mblnr',12),("סמן GR ידני",'grind',8),
      ("חשבונית לוגיסטית (דוח)",'r_inv',13),("חשבונית ספק (דוח)",'r_vinv',12),("סטטוס חשבונית (דוח)",'r_invst',14),("סטטוס סט (דוח)",'r_setst',18),("סטטוס מערכת (דוח)",'r_sysst',14),("פעילות אחרונה (דוח)",'r_act',16),
      ("תאריך מסמך (דוח)",'r_doc',12),("תאריך חשבונית ספק",'r_vdate',12),("תאריך פעילות",'r_actdate',12),("תאריך פירעון",'r_due',12),
      ("הסטטוס שלנו",'our',28),("חשבונית אצלנו",'our_inv',12),("שולם אצלנו",'our_paid',8),("סטורנו אצלנו",'our_rev',8),("סיבת סטורנו",'our_stgrd',8)]
ws2.cell(row=1,column=1,value=f"{len(rows)} סטים עד 10,000 ₪ במסלול הירוק הרגיל מ-01.01.2026 · ללא נותני שירותי מחשוב · עמודת 'תוצאה' צבועה").font=Font(name=F,bold=True,size=11)
for c,(h,k,w) in enumerate(cols,1):
    x=ws2.cell(row=3,column=c,value=h); x.fill=H; x.font=HF; x.border=B; x.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); ws2.column_dimensions[get_column_letter(c)].width=w
for i,r in enumerate(rows,4):
    for c,(h,k,w) in enumerate(cols,1):
        v=r[k]; x=ws2.cell(row=i,column=c,value=v); x.font=Font(name=F,size=9); x.border=B
        x.alignment=Alignment(horizontal="center" if isinstance(v,(int,float,dt.date)) and not isinstance(v,bool) else "right",vertical="top")
        if isinstance(v,float): x.number_format='#,##0'
        if k=='res' and v in VF: x.fill=VF[v]
ws2.freeze_panes="B4"; ws2.auto_filter.ref=f"A3:{get_column_letter(len(cols))}{3+len(rows)}"; ws2.row_dimensions[3].height=42
wb.save(OUT); print("saved")
