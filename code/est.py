"""Join loan disclosures to security auctions. Apply all treatments day by day."""
from collections import Counter,defaultdict
from fractions import Fraction as F
from panel import FLOOR
from guard import guard, tape_for, thresholds, repricing
from exact import feasible_balance, pivotal, retained, intact_blocks

# Same-day names suffice in every specification except the lagged-inventory checks.
codes={
'ASL CAPITAL MARKETS':'ASL','ASL Capital Markets Inc.':'ASL',
'BARCLAYS CAPITAL':'Barclays','Barclays Capital Inc.':'Barclays',
'BMO':'BMO','Bank of Montreal, Chicago Branch':'BMO','BMO Capital Markets Corp.':'BMO',
'BNP PARIBAS':'BNP','BNP Paribas Securities Corp.':'BNP',
'BNS':'BNS','Bank of Nova Scotia, New York Agency':'BNS',
'BOFA SECURITIES':'BofA','BofA Securities, Inc.':'BofA',
'CANTOR':'Cantor','Cantor Fitzgerald & Co.':'Cantor',
'CITIGROUP':'Citi','Citigroup Global Markets Inc.':'Citi',
'CREDIT SUISSE NEW YORK BRANCH':'CS','Credit Suisse AG, New York Branch':'CS',
'DAIWA':'Daiwa','Daiwa Capital Markets America Inc.':'Daiwa',
'DEUTSCHE':'DB','Deutsche Bank Securities Inc.':'DB',
'GOLDMAN SACHS':'GS','Goldman Sachs & Co. LLC':'GS',
'HSBC':'HSBC','HSBC Securities (USA) Inc.':'HSBC',
'JEFFERIES':'Jefferies','Jefferies LLC':'Jefferies',
'JP MORGAN':'JPM','J.P. Morgan Securities LLC':'JPM',
'MIZUHO':'Mizuho','Mizuho Securities USA LLC':'Mizuho',
'MORGAN STANLEY':'MS','Morgan Stanley & Co. LLC':'MS',
'NATWEST MARKETS':'NatWest','NatWest Markets Securities Inc.':'NatWest',
'NOMURA':'Nomura','Nomura Securities International, Inc.':'Nomura',
'PIERPONT':'Santander','Amherst Pierpont Securities LLC':'Santander',
'Santander US Capital Markets LLC':'Santander',
'RBC CAPITAL MARKETS':'RBC','RBC Capital Markets, LLC':'RBC',
'SOCIETE GENERALE':'SG','Societe Generale, New York Branch':'SG',
'TDS':'TD','TD Securities (USA) LLC':'TD',
'UBS':'UBS','UBS Securities LLC.':'UBS',
'WELLS FARGO':'WF','Wells Fargo Securities, LLC':'WF'}
specs={'blank':('blind','none',0),'clip':('clip','none',0),
       'spare':('spare','none',0),'lot':('serial','none',0),
       'margin':('spare','none',F(1,10)),'coarse':('spare','none',1),
       'past':('spare','past',0),'plus':('spare','plus',0),
       'clipplus':('clip','plus',0),'lotplus':('serial','plus',0)}

def audit(rs,items,stats,counts):
    by={x.i:x for x in items}
    assert len(by)==len(items)
    for r in rs:
        assert r.i in by
    for i,x in by.items():
        if x.a:
            assert abs(10*stats[i]-x.w*x.a)*2<=x.a
    for (b,i),z in counts.items():
        assert 4*z<=by[i].t
    return all(x.v>=x.a for x in items)

def compute(data,ops,books):
    carry=[]
    result=[]; days=[]; exclusions=[]
    for d in sorted(data):
        raw=data[d]
        assert len(set(codes[l.b] for l in raw))==len(set(l.b for l in raw))
        rs=[l._replace(b=codes[l.b]) for l in raw]
        active=[l for l in carry if l.ret>=d]
        carry=active+rs
        if d<'2021-10-06':
            exclusions.append((d,'warmup',len(rs)))
            continue
        if len(ops[d])>1:
            exclusions.append((d,'multiple',len(rs)))
            continue
        who=defaultdict(set);wins=Counter();P=Counter();tape=defaultdict(set)
        prices=Counter();fees=Counter();ticks=Counter();lines=defaultdict(list)
        W=Counter()
        for l in rs:
            b,i=l.b,l.i
            W[b]+=l.q;who[i].add(b);wins[b,i]+=l.q
            tape[b,i].add(l.p-FLOOR);prices[i]+=l.q*l.p
            P[i]+=l.q*(l.p-FLOOR);ticks[b,i]+=l.q*(l.p-FLOOR)
            fees[i]+=l.mv*(l.p-FLOOR)*l.term
            lines[i].append(l)
        assert max(map(len,tape.values()))<=2 and max(W.values())<=5000
        good=audit(rs,books[d],prices,wins)
        if not good:
            exclusions.append((d,'capacity',len(rs)))
            continue
        by={x.i:x for x in books[d]}
        full=[i for i,x in by.items() if x.s==x.a and x.s>0]
        short=[x for x in books[d] if x.s>x.a]
        prior=Counter()
        totals=Counter()
        for l in active:
            prior[l.b,l.i]+=l.q
            totals[l.i]+=l.q
        unaccounted=sum(max(0,x.o-totals[i]) for i,x in by.items())
        gross=Counter();upper=Counter();box=Counter()
        for (b,i),z in prior.items():
            gross[b]+=z
            box[b,i]=min(z,by[i].o) if i in by else z
            upper[b]+=box[b,i]
        # No positive headroom on any date with unreconciled prior inventory.
        h={'none':{},'past':{},'plus':{}}
        if not unaccounted:
            for b,n in W.items():
                h['past'][b]=max(5000-n-gross[b],0)
                h['plus'][b]=max(5000-n-upper[b],0)
        tab=tape_for(full,who,wins,P)
        sets={j:thresholds(tab,short,wins,P,rule,h[g],eps=eps)for j,(rule,g,eps)in specs.items()}
        outer=pivotal(tab,short,who,tape,P,lambda b,j: wins[b,j.i]<j.t//4)
        inner=(outer if unaccounted else
               pivotal(tab,short,who,tape,P,feasible_balance(by,W,wins,box)))
        assert all(inner[b]<=outer[b] for b in inner)
        day=Counter(days=1,loan_lines=len(rs),issues=len(by),dealers=len(W),active_late=sum(l.late for l in rs),
                    under=sum(x.o>totals[i] for i,x in by.items()),
                    past_slack=len([b for b in W if h['past'].get(b,0)]),
                    plus_slack=len([b for b in W if h['plus'].get(b,0)]),
                    short=len(short),tight=sum(0<x.v==x.a for x in short),
                    spare_supply=sum(x.v>x.a for x in short),
                    zero_supply=sum(x.v==0 for x in short),
                    active_short=sum(x.v>0 for x in short),
                    asked=sum(x.s for x in by.values()),
                    par=sum(W.values()),full=len(full),
                    bps_total=sum(prices.values()),bps_premium=sum(P.values()),
                    scheduled=sum(l.mv*l.p*l.term for l in rs),extra=sum(fees.values()),
                    line_late=sum(l.mv*l.p*l.term for l in rs if l.late),
                    ground=sum(l.mv*FLOOR*l.term for l in rs),
                    prem_missed=sum(fees[x.i] for x in short),
                    total_late_par=sum(l.q for l in rs if l.late),
                    max_dealer=max(W.values()),
                    full_par=sum(by[i].a for i in full),
                    full_bids=sum(len(who[i]) for i in full),
                    full_positive=sum(P[i]>0 for i in full),
                    prem_par=sum(by[i].a for i in full if P[i]),
                    positive_loan_lines=sum(len(lines[i])for i in full if P[i]),
                    floor_only=sum(not P[i] for i in full))
        assert day['scheduled']==day['extra']+day['ground']
        for i in full:
            x=by[i]
            if not P[i]:continue
            L=lines[i]
            assert len({l.term for l in L})==1
            row=dict(day=d,cusip=i,category=x.desc.split()[0],q=x.a,v=x.v,t=x.t,o=x.o,
                     bidders=len(who[i]),dealers=len(W),days=L[0].term,
                     premium=P[i],fee=fees[i],late=int(any(l.late for l in L)),
                     y=sum(l.mv for l in L),maxown=max(wins[b,i]for b in who[i]),
                     at_floor=sum(ticks[b,i]==0 for b in who[i]),
                     deferred=int(any(P[k]==0 for b in who[i] for k in full if wins.get((b,k),0))),
                     only_own=int(len([b for b in who[i]if ticks[b,i]])==1),
                     lower_price=max(F(2*l.mv-1,2*l.q) for l in L),
                     upper_price=min(F(2*l.mv+1,2*l.q) for l in L))
            assert row['lower_price']<=row['upper_price']
            row['price']=(row['lower_price']+row['upper_price'])/2
            for j,(_,g,eps) in specs.items():
                keep=guard(x.a,P[i],who[i],sets[j],eps=eps)
                saved=P[i]-keep
                row[j]=saved
                if j=='spare':
                    qty={b:wins[b,i] for b in who[i]}
                    original={b:ticks[b,i] for b in who[i]}
                    new=repricing(qty,original,keep)
                    row['one']=sum(min(original[b],saved) for b in who[i])
                    row['active']=sum(new[b]is not None for b in who[i])
                    high=sum(l.q for l in L if l.p>FLOOR)
                    row['onebp']=P[i] if keep==0 else (P[i]-high if high>=keep else 0)
                    # No guard from any full issue won by a floor-only co-winner.
                    fee_payers=[b for b in who[i] if ticks[b,i]]
                    row['payer']=P[i]-guard(x.a,P[i],fee_payers,sets[j])
                    assert row['payer']>=saved
                    cap=guard(x.a,P[i],who[i],sets[j],grid=False)
                    row['continuous']=P[i]-cap
                    assert cap>=keep
            row['blocks']=intact_blocks([(l.q,l.p-FLOOR) for l in L],row['spare'])
            row['sharp']=P[i]-retained(x.a,P[i],who[i],outer)
            row['box']=P[i]-retained(x.a,P[i],who[i],inner)
            assert 0<=row['blocks']<=row['spare']
            assert row['lot']<=row['sharp']<=row['box']<=P[i]
            assert row['lotplus']<=row['box']
            assert 0<=row['blank']<=row['clip']<=row['spare']<=row['lot']<=row['lotplus']<=P[i]
            assert row['spare']<=row['past']<=row['plus']<=row['lotplus']
            assert row['clip']<=row['clipplus']<=row['plus']
            assert row['coarse']<=row['margin']<=row['spare']<=row['one']<=P[i]
            result.append(row)
        day['d']=d
        days.append(dict(day))
    return result,days,exclusions
