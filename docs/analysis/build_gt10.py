import sys, openpyxl, collections, datetime as dt, re
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
DET, TRK, REP, OUT = sys.argv[1:5]
MAN = sys.argv[5] if len(sys.argv)>5 else None
manual={}
if MAN:
    for ln in open(MAN,encoding='utf-8').read().splitlines()[1:]:
        a=ln.split('\t'); manual[a[0]]=(a[1],a[2])
START=dt.datetime(2026,1,1); FIX1=dt.datetime(2026,4,15); FIX2=dt.datetime(2026,12,1)
def load(p):
    ws=openpyxl.load_workbook(p, read_only=True, data_only=True).worksheets[0]
    rows=list(ws.iter_rows(values_only=True)); return list(rows[0]), rows[1:]
hD,D=load(DET); hT,T=load(TRK); hR,R=load(REP)
def s(x): return '' if x is None else str(x).strip()
def num(x):
    try: return float(x or 0)
    except: return 0.0
def d(x): return x.date() if isinstance(x,dt.datetime) else None
Tm={s(r[0]).lstrip('0'):r for r in T}; Rm={}
for r in R: Rm.setdefault(s(r[2]).lstrip('0'), r)
# ---- population: >10K, registered from 01.01.2026 (or undated), ALL tracks ----
pop=[]
for x in D:
    q=s(x[0]).lstrip('0'); r=Rm.get(q); t=Tm.get(q)
    date=x[1] if isinstance(x[1],dt.datetime) else None
    if date and date<START: continue
    amt=num(r[22]) if r else 0.0
    if amt<=0: amt=num(x[6])
    if amt<=10000: continue
    pop.append((q,x,r,t,date,amt))
# ---- official CS track vendors ----
cs_official={q for q,x,r,t,date,amt in pop if s(x[27])=='X' or num(x[26])>0}
cs_vendors=collections.Counter(s(r[5]) for q,x,r,t,date,amt in pop if q in cs_official and r)
IT_WORDS=r'מחשב|תוכנה|מערכות|טכנולוג|איי\.?טי|אי\.? ?טי|מידע|IT|סיסטמ|דיגיטל|סייבר|תקשורת|מיחשוב|לינק|קונסיסט|מטריקס|פרולוג|מלם|נס א\.ט|קומבלק|לוג-און|א\.מ\.ן'
def classify(q,x,r,amt):
    if q in cs_official: return 'שירותי מחשוב - מסומן', 'יש לו נומרטור/סמן computer service'
    v=s(r[5]) if r else ''; txt=(s(r[6])+' '+s(r[10])) if r else ''
    reasons=[]
    if v and v in cs_vendors: reasons.append(f'אותו ספק כמו במסלול שירותי המחשוב ({cs_vendors[v]} סטים שם)')
    if re.search(IT_WORDS, v): reasons.append('שם הספק - חברת מחשוב/תוכנה')
    if re.search(r'רישיון|רשיון|תוכנה|מחשוב|שרת|ענן|סייבר|תחזוקת מערכ', txt): reasons.append('תיאור הבקשה - תוכנה/מחשוב')
    if amt>100000: reasons.append('מעל 100,000 ₪ - מחוץ לכל טווח של המסלול הירוק')
    if reasons: return 'חשד - לא מסלול ירוק רגיל', '; '.join(reasons)
    return 'מסלול ירוק רגיל', ''
def verdict(x,date,amt):
    mon=s(x[25])=='X'; ex=s(x[29])=='X'
    if date is None: return 'טרם טופל','אין תאריך/שעה/סימון ב-GRPO_DET - טרם בוצעה פעולה'
    if date<FIX1:
        if amt>50000: return 'שגיאה','נרשם מחוץ לטווח (התקרה הייתה 50,000)'
        if mon: return 'תקין','סומן לבקרה מפצה לפי כלל 50,000 שהיה בתוקף'
        return 'לבדיקה','בטווח אך ללא סימון'
    if date<FIX2:
        if mon: return 'שגיאה','סומן MONITOR במקום EXTRA - נספר בנומרטור בטעות (התקלה)'
        if ex: return 'תקין','סומן EXTRA - חריגת סכום'
        return 'לבדיקה','ללא סימון (לא MONITOR ולא EXTRA)'
    if ex: return 'תקין','סומן EXTRA - חריגת סכום'
    if mon: return 'שגיאה','סומן MONITOR אחרי התיקון'
    return 'לבדיקה','ללא סימון (לא MONITOR ולא EXTRA)'
def outcome(x,r,t,date):
    inv_st=s(r[11]) if r else ''; set_st=s(r[3]) if r else ''; our=s(t[1]) if t else ''
    if (t and s(t[15])=='X') or inv_st in ('בוטלה','נמחק'): return 'סטורנו / בוטל'
    if set_st=='נדחה' or our in ('01','02','03','06'): return 'נדחה'
    if date is None: return 'טרם טופל'
    if s(x[17]): return 'עבר אוטומטית'
    if r and s(r[13]): return 'חשבונית ידנית'
    return 'פתוח'
CUT=dt.datetime(2026,5,14)
rows=[]
for q,x,r,t,date,amt in pop:
    track,why=classify(q,x,r,amt); res,expl=verdict(x,date,amt)
    if q in cs_official: res,expl='מסלול נפרד','מסלול שירותי מחשוב - מונה וסימון משלו'
    rows.append(dict(q=q,track=track,why=why,res=res,expl=expl,outc=outcome(x,r,t,date),date=d(x[1]),amt=amt,
        band='10K–50K' if amt<=50000 else '50K–100K' if amt<=100000 else 'מעל 100K',
        bukrs=s(x[23]), numer=s(x[24]), mon='X' if s(x[25])=='X' else '', extra='X' if s(x[29])=='X' else '',
        csnum=int(num(x[26])) or '', csmon='X' if s(x[27])=='X' else '', pblock=s(x[28]),
        g_mblnr=s(x[9]), g_belnr=s(x[17]), g_gjahr=s(x[18]) if s(x[18]) not in ('0000','') else '', grind=s(x[11]), req=s(x[3]),
        vendor=s(r[5]) if r else '', vnum=s(r[4]) if r else '', po=s(r[1]) if r else '', desc=s(r[6]) if r else '', potxt=s(r[10]) if r else '', requester=s(r[8]) if r else '',
        r_inv=s(r[13]) if r else '', r_vinv=s(r[9]) if r else '', r_invst=s(r[11]) if r else '', r_setst=s(r[3]) if r else '', r_sysst=s(r[0]) if r else '', r_act=s(r[15]) if r else '',
        r_doc=d(r[17]) if r else None, r_vdate=d(r[18]) if r else None, r_actdate=d(r[20]) if r else None, r_due=d(r[21]) if r else None,
        our=(s(t[1])+' '+s(t[2])).strip() if t else '(לא בטבלה)', our_inv=s(t[6]) if t else '', our_paid='X' if t and s(t[12])=='X' else '', our_rev='X' if t and s(t[15])=='X' else '', our_stgrd=s(t[16]) if t else ''))
for r in rows:
    g,srcc=manual.get(r['q'],(None,None))
    if g is None: g='שירותי מחשוב' if r['track']!='מסלול ירוק רגיל' else 'מסלול ירוק רגיל'; srcc='אוטומטי'
    r['auto']=r['track']; r['track']=g; r['cls']=('נבדק ידנית' if srcc=='ידני' else 'אוטומטי')
    if g=='שירותי מחשוב': r['res'],r['expl']='מסלול נפרד','שירותי מחשוב - לא נמדד במסלול הירוק'
order={'שירותי מחשוב':1,'מסלול ירוק רגיל':0}
rows.sort(key=lambda r:(order[r['track']], -r['amt']))
C=collections.Counter
print("pop:", len(rows), C(r['track'] for r in rows)); print("verdicts (regular):", C(r['res'] for r in rows if r['track']=='מסלול ירוק רגיל')); print("outcome (regular):", C(r['outc'] for r in rows if r['track']=='מסלול ירוק רגיל'))
# ================= workbook =================
wb=openpyxl.Workbook(); F="Arial"; thin=Side(style="thin",color="BFBFBF"); B=Border(left=thin,right=thin,top=thin,bottom=thin)
H=PatternFill("solid",fgColor="1F3864"); HF=Font(name=F,bold=True,color="FFFFFF",size=10)
RED=PatternFill("solid",fgColor="F8CBAD"); PUR=PatternFill("solid",fgColor="D9C3E6")
VF={'שגיאה':PatternFill("solid",fgColor="FF9999"),'תקין':PatternFill("solid",fgColor="C6EFCE"),'לבדיקה':PatternFill("solid",fgColor="FFEB9C"),'טרם טופל':PatternFill("solid",fgColor="BDD7EE")}
# ---- sheet 1: summary ----
ws=wb.active; ws.title="סיכום"; ws.sheet_view.rightToLeft=True
def put(r,c,v,bold=False,fill=None,size=10,numfmt=None):
    x=ws.cell(row=r,column=c,value=v); x.font=Font(name=F,bold=bold,size=size); x.border=B; x.alignment=Alignment(horizontal="right" if isinstance(v,str) else "center",vertical="top",wrap_text=True)
    if fill: x.fill=fill
    if isinstance(v,(int,float)) and not isinstance(v,bool): x.number_format='#,##0'
    return x
reg=[r for r in rows if r['track']=='מסלול ירוק רגיל']; off=[r for r in rows if r['track']=='שירותי מחשוב']
r0=1; put(r0,1,"סטים מעל 10,000 ₪ שנרשמו מ-01.01.2026 — מסלול ירוק רגיל, ללא נותני שירותי מחשוב (סיווג אחרי בדיקה ידנית של משה)",bold=True,size=12); r0+=2
hdr=["","מסלול ירוק רגיל","שירותי מחשוב (הוצאו)","סה\"כ בטבלה"]
for c,h in enumerate(hdr,1): put(r0,c,h,bold=True,fill=H).font=HF
def line(label,f):
    global r0; r0+=1; put(r0,1,label); put(r0,2,sum(1 for r in reg if f(r)),bold=True); put(r0,3,sum(1 for r in off if f(r)),fill=PUR); put(r0,4,sum(1 for r in rows if f(r)))
line("סטים", lambda r:True)
line("סכום כולל ₪", lambda r:False)  # placeholder, overwrite
put(r0,2,round(sum(r['amt'] for r in reg)),bold=True); put(r0,3,round(sum(r['amt'] for r in off)),fill=PUR); put(r0,4,round(sum(r['amt'] for r in rows)))
line("  10,000–50,000", lambda r:r['band']=='10K–50K'); line("  50,000–100,000", lambda r:r['band']=='50K–100K'); line("  מעל 100,000", lambda r:r['band']=='מעל 100K')
r0+=1
line("סומנו MONITOR (בקרה מפצה)", lambda r:r['mon']=='X'); line("סומנו EXTRA (חריגת סכום)", lambda r:r['extra']=='X'); line("ללא שום סימון", lambda r:not r['mon'] and not r['extra'] and not r['csnum'] and not r['csmon'])
line("ללא תאריך רישום (טרם טופל)", lambda r:r['date'] is None)
r0+=1
line("תוצאה: תקין", lambda r:r['res']=='תקין'); line("תוצאה: שגיאה (התקלה - MONITOR במקום EXTRA)", lambda r:r['res']=='שגיאה'); line("תוצאה: לבדיקה", lambda r:r['res']=='לבדיקה'); line("תוצאה: טרם טופל", lambda r:r['res']=='טרם טופל')
r0+=2; put(r0,1,"תוצאת המסלול - מסלול ירוק רגיל בלבד (ללא חשודים וללא שירותי מחשוב)",bold=True,size=11); r0+=1
for c,h in enumerate(["תוצאה","מ-01.01.2026 סה\"כ","  מזה סומנו EXTRA (תקין)","  מזה סומנו MONITOR בטעות (שגיאה)","מ-14.05.2026 סה\"כ","  מזה סומנו EXTRA (תקין)","  מזה סומנו MONITOR בטעות (שגיאה)"],1): put(r0,c,h,bold=True,fill=H).font=HF
OUTS=['עבר אוטומטית','חשבונית ידנית','סטורנו / בוטל','נדחה','פתוח','טרם טופל']
def after(r): return r['date'] is not None and dt.datetime(r['date'].year,r['date'].month,r['date'].day)>=CUT
for k in OUTS+['סה"כ']:
    r0+=1; bb=(k=='סה"כ'); f=(lambda r: True) if bb else (lambda r,k=k: r['outc']==k)
    put(r0,1,k,bold=bb)
    for base,c0 in ((reg,2),([r for r in reg if after(r)],5)):
        sel=[r for r in base if f(r)]
        put(r0,c0,len(sel),bold=bb); put(r0,c0+1,sum(1 for r in sel if r['extra']=='X'),bold=bb); put(r0,c0+2,sum(1 for r in sel if r['mon']=='X' and r['extra']!='X'),bold=bb,fill=VF['שגיאה'])
r0+=1; put(r0,1,"'עבר אוטומטית' = חשבונית ב-GRPO_DET · 'חשבונית ידנית' = חשבונית בדוח הספק בלבד · 'נדחה' = דוח ספק 'נדחה' או סטטוס 01/02/03/06 אצלנו"); r0+=1
line("עם חשבונית לוגיסטית (דוח ספק)", lambda r:bool(r['r_inv'])); line("שולמו (דוח ספק)", lambda r:r['r_invst']=='שולמה'); line("נדחו (דוח ספק 'נדחה' או סטטוס 01/02/03/06)", lambda r:r['r_setst']=='נדחה' or r['our'][:2] in ('01','02','03','06'))
line("בוטלו / סטורנו", lambda r:r['our_rev']=='X' or r['r_invst'] in ('בוטלה','נמחק')); line("עברו אוטומטית (חשבונית ב-GRPO_DET)", lambda r:bool(r['g_belnr']))
line("עם חשבונית בדוח אבל 07 אצלנו", lambda r:bool(r['r_inv']) and r['our'].startswith('07'))
r0+=2; put(r0,1,"איך נקבעה הקבוצה",bold=True,size=11); r0+=1
for t in ["• 'שירותי מחשוב' = סימון computer service ב-GRPO_DET (294) + 145 סטים שמשה בדק וסיווג ידנית כמסלול מחשוב", "• 'מסלול ירוק רגיל' = כל השאר (625 אוטומטי) + 41 סטים שהיו בחשד ומשה בדק ואישר כרגיל", "• עמודה 'סיווג' בגיליון הנתונים: אוטומטי / נבדק ידנית. עמודה 'סיווג אוטומטי מקורי' שומרת את הסיווג לפני הבדיקה."]:
    put(r0,1,t); r0+=1
r0+=1; r0+=1; put(r0,1,"ציר הזמן",bold=True,size=11); r0+=1
for t in ["עד 14.04.2026 - תקרה 50,000; סטים 10K–50K סומנו MONITOR כחוק","15.04.2026 - עדכון: סטים מעל 10K מסומנים EXTRA. התקלה: חלקם סומנו MONITOR","01.12.2026 - תיקון התקלה. מאז: אפס MONITOR מעל 10K"]:
    put(r0,1,t); r0+=1
for i,w in enumerate([58,16,20,16,24,16,22],1): ws.column_dimensions[get_column_letter(i)].width=w
# ---- sheet 2: data ----
ws2=wb.create_sheet("נתונים"); ws2.sheet_view.rightToLeft=True
cols=[("סט",'q',11),("קבוצה",'track',16),("סיווג",'cls',11),("סיווג אוטומטי מקורי",'auto',22),("סיבת החשד המקורי",'why',40),("תוצאה",'res',10),("הסבר התוצאה",'expl',40),("תוצאת המסלול",'outc',14),
      ("תאריך רישום GRPO",'date',12),("סכום ₪",'amt',12),("טווח",'band',10),("קוד חברה",'bukrs',8),("ספק",'vendor',28),("מס' ספק",'vnum',10),("הזמנת רכש",'po',12),("תיאור הבקשה",'desc',30),("טקסט הזמנה",'potxt',34),("דורש",'requester',14),
      ("MONITOR",'mon',8),("EXTRA",'extra',7),("נומרטור",'numer',8),("CS נומרטור",'csnum',9),("CS monitor",'csmon',9),("חסימת תשלום",'pblock',8),
      ("חשבונית אוטומטית (GRPO)",'g_belnr',13),("שנה (GRPO)",'g_gjahr',8),("טובין (GRPO)",'g_mblnr',12),("סמן GR ידני",'grind',8),
      ("חשבונית לוגיסטית (דוח)",'r_inv',13),("חשבונית ספק (דוח)",'r_vinv',12),("סטטוס חשבונית (דוח)",'r_invst',14),("סטטוס סט (דוח)",'r_setst',18),("סטטוס מערכת (דוח)",'r_sysst',14),("פעילות אחרונה (דוח)",'r_act',16),
      ("תאריך מסמך (דוח)",'r_doc',12),("תאריך חשבונית ספק",'r_vdate',12),("תאריך פעילות",'r_actdate',12),("תאריך פירעון",'r_due',12),
      ("הסטטוס שלנו",'our',28),("חשבונית אצלנו",'our_inv',12),("שולם אצלנו",'our_paid',8),("סטורנו אצלנו",'our_rev',8),("סיבת סטורנו",'our_stgrd',8)]
ws2.cell(row=1,column=1,value=f"{len(rows)} סטים מעל 10,000 ₪ מ-01.01.2026 — {len(reg)} מסלול ירוק רגיל · {len(off)} שירותי מחשוב (סגול, הוצאו מהסיכום) · עמודה 'תוצאה' צבועה").font=Font(name=F,bold=True,size=11)
for c,(h,k,w) in enumerate(cols,1):
    x=ws2.cell(row=3,column=c,value=h); x.fill=H; x.font=HF; x.border=B; x.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); ws2.column_dimensions[get_column_letter(c)].width=w
for i,r in enumerate(rows,4):
    rowfill = PUR if r['track']=='שירותי מחשוב' else None
    for c,(h,k,w) in enumerate(cols,1):
        v=r[k]; x=ws2.cell(row=i,column=c,value=v); x.font=Font(name=F,size=9); x.border=B
        x.alignment=Alignment(horizontal="center" if isinstance(v,(int,float,dt.date)) and not isinstance(v,bool) else "right",vertical="top",wrap_text=False)
        if isinstance(v,float): x.number_format='#,##0'
        if rowfill: x.fill=rowfill
        if k=='res' and v in VF: x.fill=VF[v]
ws2.freeze_panes="B4"; ws2.auto_filter.ref=f"A3:{get_column_letter(len(cols))}{3+len(rows)}"; ws2.row_dimensions[3].height=42
wb.save(OUT); print("saved")
