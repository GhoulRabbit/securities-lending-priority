"""Jointly feasible dealer shares of the certified fee reduction.
All cut, flow and allocation comparisons use rational numbers.
"""
from collections import defaultdict,Counter,deque
from fractions import Fraction as F
from itertools import combinations
from random import Random
from report import table,fmt

class Flow:
    def __init__(self):
        self.adj=defaultdict(list)
        self.res=Counter()

    def arc(self,u,v,c):
        if not c:
            return
        assert c>0 and not self.res[u,v] and not self.res[v,u]
        self.adj[u].append(v)
        self.adj[v].append(u)
        self.res[u,v]=c

    def solve(self):
        flow=0
        while True:
            via={'s':None}
            q=deque(['s'])
            while q and 't' not in via:
                u=q.popleft()
                for v in self.adj[u]:
                    if v not in via and self.res[u,v]>0:
                        via[v]=u
                        q.append(v)
            if 't' not in via:
                return flow,{u[1] for u in via if u!='s' and u[0]=='b'}
            edges=[]
            v='t'
            while v!='s':
                u=via[v]
                edges.append((u,v))
                v=u
            c=min(self.res[e] for e in edges)
            flow+=c
            for u,v in edges:
                self.res[u,v]-=c
                self.res[v,u]+=c

def game(pools):
    """Each pool is (unit fee, issue cut, {dealer: old premium in ticks})."""
    single=Counter()
    total=F(0)
    for v,k,t in pools:
        assert 0<k<=sum(t.values()) and v>0
        total+=v*k
        for b,m in sorted(t.items()):
            assert m>0
            single[b]+=v*min(m,k)
    def value(S):
        return sum(v*min(k,sum(m for b,m in t.items() if b in S))for v,k,t in pools)
    return single,total,value

def fair(pools,brute=False):
    single,total,value=game(pools)
    allsolo=sum(single.values())
    active=set(single)
    assert active and total>0
    ratio=F(total,allsolo)
    tight=active
    rounds=0
    while True:
        network=Flow()
        rounds+=1
        for b,w in sorted(single.items()):
            network.arc('s',('b',b),ratio*w)
        for i,(v,k,t) in enumerate(pools):
            network.arc(('i',i),'t',v*k)
            for b,m in sorted(t.items()):
                network.arc(('b',b),('i',i),v*m)
        delivered,S=network.solve()
        if delivered==ratio*allsolo:
            break
        assert S and delivered<ratio*allsolo
        den=sum(single[b] for b in S)
        low=value(S)
        assert low+ratio*(allsolo-den)==delivered
        tight=S
        assert low/den<ratio
        ratio=F(low,den)
    assert value(tight)==ratio*sum(single[b]for b in tight)
    if brute:
        got=min(F(value(set(S)),sum(single[b]for b in S))
                for n in range(1,len(active)+1) for S in combinations(sorted(active),n))
        assert ratio==got
    # Complete the flow to a full allocation, then round by largest remainder.
    receipts=Counter()
    deficit=Counter()
    lottery=Counter()
    for i,(v,k,t) in enumerate(pools):
        exact={b:F(network.res[('i',i),('b',b)],v) for b in sorted(t)}
        left=k-sum(exact.values())
        for b in sorted(exact):
            inc=min(left,t[b]-exact[b])
            assert inc>=0
            exact[b]+=inc
            left-=inc
        assert not left
        z={b:x.numerator//x.denominator for b,x in exact.items()}
        rest=k-sum(z.values())
        for b in sorted(exact,key=lambda b:(z[b]-exact[b],b))[:rest]:
            z[b]+=1
        assert sum(z.values())==k
        for b in z:
            assert 0<=z[b]<=t[b] and abs(z[b]-exact[b])<1
            receipts[b]+=v*z[b]
            lottery[b]+=v*exact[b]
            if exact[b].denominator>1:
                deficit[b]+=v
    assert sum(receipts.values())==sum(lottery.values())==total
    assert all(lottery[b]>=ratio*single[b] for b in active)
    assert all(receipts[b]>=ratio*single[b]-deficit[b] for b in active)
    assert min(F(lottery[b],single[b]) for b in active)==ratio
    # Maximize the number of dealers that can each take at least one tick.
    one=Flow()
    for b in sorted(active):
        one.arc('s',('b',b),1)
    for i,(v,k,t) in enumerate(pools):
        one.arc(('i',i),'t',k)
        for b in sorted(t):
            one.arc(('b',b),('i',i),1)
    matched,Y=one.solve()
    left=len(active)-matched
    assert left==len(Y)-sum(k for v,k,t in pools if Y.intersection(t))
    assert 0<=left<=sum(receipts[b]==0 for b in active)
    if brute:
        assert left==max(len(U)-sum(k for v,k,t in pools if U.intersection(t))
                     for m in range(len(active)+1)for U in map(set,combinations(sorted(active),m)))
    return dict(rounds=rounds,dealers=len(active),witness=len(tight),must_zero=left,
                ratio=ratio,whole=F(total,allsolo),paid=total,
                solo=allsolo,worst=max(ratio*single[b]-receipts[b] for b in active),
                fraction=min(F(receipts[b],single[b])for b in active),
                any_zero=sum(receipts[b]==0 for b in active))

def tiny():
    rng=Random(21917)
    for _ in range(500):
        n=rng.randint(1,7)
        pools=[]
        for _ in range(rng.randint(1,6)):
            t={b:rng.randint(1,11) for b in rng.sample(range(n),rng.randint(1,n))}
            k=rng.randint(1,sum(t.values()))
            pools.append((F(rng.randint(1,7),rng.randint(1,7)),k,t))
        fair(pools,brute=True)
    return 500

def share(data,rows,out):
    daily=defaultdict(list)
    for x in rows:
        daily[x['day']].append(x)
    tab=[]
    results=[]
    for date,z in sorted(daily.items()):
        premiums=defaultdict(Counter)
        for l in data[date]:
            if l.p>5:
                premiums[l.i][l.b]+=l.q*(l.p-5)
        pools=[]
        for x in sorted(z,key=lambda t:t['cusip']):
            if x['spare']:
                v=x['days']*x['price']/36000
                pools.append((v,x['spare'],premiums[x['cusip']]))
        if not pools:
            continue
        b=fair(pools)
        assert b['solo']==sum(t['one']*t['days']*t['price']/36000 for t in z)
        if date=='2023-07-26':
            v,k,t=next(a for a in pools if a[1]==3)
            assert b['ratio']==F(1,9) and b['must_zero']==6 and len(t)==14
            assert len(set(t)-set().union(*(set(u) for _,j,u in pools if j!=3)))==9
        results.append((date,b))
        fields={k:fmt(y,8) if k in ('ratio','whole','fraction') else
                (y if isinstance(y,int) else fmt(y,4)) for k,y in b.items()}
        tab.append(dict(date=date,**fields))
    table(out,'sharing',tab)
    a=sorted(q['ratio'] for _,q in results)
    n=len(a)
    return dict(tiny_games=tiny(),dates=n,participants=sum(b['dealers'] for _,b in results),
                all_unilateral=sum(x==1 for x in a),strict_cut=sum(b['ratio']<b['whole'] for _,b in results),
                below90=sum(x<F(9,10)for x in a),below50=sum(x<F(1,2)for x in a),
                median=fmt((a[(n-1)//2]+a[n//2])/2,8),minimum=fmt(a[0],8),
                low_dates=[date for date,b in results if b['ratio']==a[0]],
                deterministic_zero=sum(b['any_zero']for _,b in results),
                unavoidable_zero=sum(b['must_zero']for _,b in results),
                days_missing=sum(b['must_zero']>0 for _,b in results),
                max_rounds=max(b['rounds']for _,b in results),
                max_dollar_shortfall=fmt(max(b['worst']for _,b in results),6))
