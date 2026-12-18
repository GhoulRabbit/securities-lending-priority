"""Value of the later-award information. Day-level constraints are never dropped."""
from fractions import Fraction as F
from collections import Counter,defaultdict
from guard import tape_for,thresholds,guard
from report import fmt,table,value

def timing(data,books,rows,out):
    grouped=defaultdict(list)
    for x in rows:
        grouped[x['day']].append(x)
    ans=defaultdict(list)
    for d,items in sorted(grouped.items()):
        won=Counter()
        prem=Counter()
        names=defaultdict(set)
        for z in data[d]:
            won[z.b,z.i]+=z.q
            names[z.i].add(z.b)
            prem[z.i]+=z.q*(z.p-5)
        full=[j.i for j in books[d]if j.a==j.s]
        short=[j for j in books[d]if j.a<j.s]
        supplies={'none':[], 'reserve_only':[i for i in full if not prem[i]],
                  'premium_only':[i for i in full if prem[i]],'all':full}
        for kind,kept in supplies.items():
            tab=tape_for(kept,names,won,prem)
            # Keep a row for every winner even if all of its evidence was withheld.
            for i in full:
                for b in names[i]:
                    tab.setdefault(b,[])
            cut=thresholds(tab,short,won,prem,'spare',{})
            for x in items:
                i=x['cusip']
                k=guard(x['q'],prem[i],names[i],cut)
                saved=prem[i]-k
                assert 0<=saved<=x['spare']
                if kind=='all':
                    assert saved==x['spare']
                ans[kind].append((d,saved,value(x),x['price']*saved*x['days']/36000))
    result=[]
    for k,n in ans.items():
        result.append(dict(evidence=k,cells_cut=sum(a>0 for d,a,b,c in n),
                     dollars=fmt(sum(c for d,a,b,c in n)),cells_lost=sum(b>c for d,a,b,c in n),
                     dates_lost=len({d for d,a,b,c in n if b>c}),
                     value_lost=fmt(sum(b-c for d,a,b,c in n))))
    table(out,'timing',result)
    return result
