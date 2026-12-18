"""Load both Federal Reserve Bank of New York releases. All par quantities
are integer millions and bid rates are integral basis points. Market values
in the raw files are reported in millions with four decimal places.
"""
from collections import defaultdict, Counter, namedtuple
from datetime import date
import json
import xlrd

Loan=namedtuple("Loan","d i b q p mv term late ret")
Book=namedtuple("Book","d i s a v o t w desc")
M=10**6
FLOOR=5
def un(x):
    n=round(x)
    assert abs(n-x)<1e-5,(n,x)
    return n

def day(t,mode):
    if isinstance(t,str):
        fields=t.strip().split()
        dt=date(int(fields[2]),'JanFebMarAprMayJunJulAugSepOctNovDec'.index(fields[0])//3+1,
                int(fields[1]))
    else:
        dt=xlrd.xldate_as_datetime(t,mode).date()
    return dt.isoformat()

def inputs(root):
    data=defaultdict(list)
    ops=defaultdict(list)
    details=defaultdict(list)
    memo={}
    def todate(t,mode):
        if (t,mode) not in memo:
            memo[t,mode]=day(t,mode)
        return memo[t,mode]
    for y in range(2021,2025):
        for q in range(1,5):
            k=f"{y}q{q}"
            if not "2021q3"<=k<="2024q3":continue
            wb=xlrd.open_workbook(str(root/(k+".xls")))
            sheet=wb.sheet_by_index(0)
            assert sheet.ncols==14 and 'cusip' in sheet.cell_value(3,9).lower()
            for n in range(4,sheet.nrows):
                r=sheet.row_values(n)
                if not any(r):continue
                d=todate(r[0],wb.datemode)
                assert d==todate(r[1],wb.datemode)
                due=todate(r[2],wb.datemode)
                ret=todate(r[3],wb.datemode)
                t=un(float(r[4]))
                assert (date.fromisoformat(due)-date.fromisoformat(d)).days==t>0
                assert ret>=due and r[5]>0 and r[6]>0
                par,rate,mv=un(r[5]),un(100*r[10]),un(10000*r[6])
                assert rate>=FLOOR
                data[d].append(Loan(d,r[9].strip(),r[12].strip(),par,rate,mv,t,
                                    int(ret!=due),ret))
            js=json.loads((root/(k+".json")).read_bytes())['seclending']['operations']
            for o in js:
                d=o['operationDate']
                assert o['settlementDate']==d and o['auctionStatus']=='Results'
                ops[d].append(o['operationId'])
                for j in ('Submitted','Accepted'):
                    assert o['totalParAmt'+j]==sum(r['parAmt'+j] for r in o['details'])
                for v in o['details']:
                    s,a,z,u,t=[(int((v[l]+M-1)//M) if l=='outstandingLoans' else un(v[l]/M)) for l in ('parAmtSubmitted','parAmtAccepted',
                                      'actualAvailToBorrow','outstandingLoans','theoAvailToBorrow')]
                    assert 0<=a<=s and min(z,u,t)>=0
                    w=un(1000*v['weightedAverageRate']) if a>0 else None
                    details[d].append(Book(d,v['cusip'].strip(),s,a,z,u,t,w,v['securityDescription'].strip()))
    assert set(ops)==set(data)==set(details)
    for d in sorted(ops):
        A=Counter();B=Counter()
        for l in data[d]:A[l.i]+=l.q
        for t in details[d]:B[t.i]+=t.a
        assert A==B,(d,A-B,B-A)
    return dict(data),dict(ops),dict(details)
