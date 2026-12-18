"""Directly test both sides of each proposed cut using the first score crossed.
Uses original names, integer cross-products and no order statistics.
"""
from collections import Counter, defaultdict

def independent(data,books,rows,days):
    by=defaultdict(dict)
    for r in rows:
        by[r['day']][r['cusip']]=r
    checked=failed=serial=sfail=links=0
    for rec in days:
        d=rec['d']
        rs=data[d]
        W=Counter()
        people=defaultdict(set)
        premium=Counter()
        levels=defaultdict(set)
        for z in rs:
            people[z.i].add(z.b)
            W[z.b,z.i]+=z.q
            premium[z.i]+=z.q*(z.p-5)
            levels[z.b,z.i].add(z.p-5)
        assert sum(z.q for z in rs)==rec['par']
        assert sum(z.term*z.mv*z.p for z in rs)==rec['scheduled']
        full={x.i:x for x in books[d] if x.s==x.a}
        short=[x for x in books[d] if x.s>x.a and x.v]
        assert {i for i in full if premium[i]}==set(by[d])
        lots=defaultdict(list)
        for i,z in full.items():
            for b in people[i]:
                lots[b].append((premium[i],z.a,W[b,i]))
        for i,r in by[d].items():
            Q=full[i].a
            M=premium[i]
            assert (Q,M)==(r['q'],r['premium'])
            def obstruct(k,strict):
                if k==M:
                    return False
                for j in short:
                    J=j.i
                    T=j.s
                    first=max((T*k+Q-1)//Q,premium[J])
                    if first*Q>M*T:
                        continue
                    for b in people[i]:
                        if strict:
                            if 4*(W[b,J]+1)>j.t:
                                continue
                            # Cheapest admissible extra rate that can displace a rival.
                            p=0
                            if j.v==j.a:
                                rival=min((min(levels[g,J]) for g in people[J] if g!=b),default=None)
                                if rival is None:
                                    continue
                                p=rival
                            maximum=M*T//Q-premium[J]
                            floor=first-premium[J]
                            rates=levels[b,J]
                            if rates:
                                if p>min(rates):
                                    continue
                                if len(rates)==2:
                                    p=min(rates)
                                if T==j.a+1:
                                    maximum=min(maximum,min(rates))
                            spread=max(floor,p)
                            if spread>maximum:
                                continue
                            trial=premium[J]+spread
                            if all(y*T>=trial*z for y,z,n in lots[b]):
                                return True
                        else:
                            room=sum(n for y,z,n in lots[b] if y*T<first*z)
                            # Direct inequalities for lack of insulation.
                            if (4*(W[b,J]+room)<j.t and room<T-j.a
                                    and (j.v==j.a or room==0)):
                                return True
                return False
            links+=len(short)*len(people[i])
            k=M-r['spare']
            assert not obstruct(k,False)
            checked+=1
            if k>0:
                assert obstruct(k-1,False)
                failed+=1
            k=M-r['sharp']
            assert not obstruct(k,True)
            serial+=1
            if k>0:
                assert obstruct(k-1,True)
                sfail+=1
    return dict(positive_pairs=links,spare_safe=checked,spare_next_fails=failed,
                serial_safe=serial,serial_next_fails=sfail)
