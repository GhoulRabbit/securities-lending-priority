"""Independent enumerations. No market data needed."""
from collections import namedtuple, Counter, defaultdict
from fractions import Fraction as F
from itertools import product, combinations_with_replacement, permutations
from functools import lru_cache
from random import Random
from guard import thresholds, tape_for, guard, repricing, bids
from exact import pivotal, feasible_balance, intact_blocks

Issue=namedtuple('Issue','i s a v t')

def identity_checks():
    n=0
    for m in range(1,16):
        for s in range(101):
            b=bids(m,s)
            assert len(b)<=2 and sum(x for x,y in b)==m and sum(x*y for x,y in b)==s
            n+=1
    # Independent enumeration of every block price, with unchanged lengths.
    cnt=0
    for lots in combinations_with_replacement(product(range(1,5),range(4)),3):
        possible=[sum(p*z for p,(z,k) in zip(pr,lots))
                  for pr in product(*(range(k+1) for z,k in lots))]
        for cap in range(max(possible)+1):
            assert max(v for v in possible if v<=cap)==intact_blocks(lots,cap)
            cnt+=1
    return n,cnt

def queues():
    # Every list of won (dealer, spread) pairs up to length three, at most two rates.
    for size in range(4):
        for x in combinations_with_replacement(product(range(2),range(3)),size):
            if all(len({r for b,r in x if b==i})<=2 for i in range(2)):
                yield x

@lru_cache(None)
def orders(q):
    if not q:
        return [()]
    high=max(r for b,r in q)
    group=tuple(sorted((b,r)for b,r in q if r==high))
    rest=tuple((b,r)for b,r in q if r!=high)
    return [a+b for a in set(permutations(group)) for b in orders(rest)]

def oracle():
    """All hidden books on one short and one full for two active dealers.
    Dealer 0 also wins a full issue. Dealer 2 can submit blocked lots.
    Vary dealer 0's full score on a half-point grid. Hold dealer 1's usable
    capacity at its local limit, or just its observed award. Any intermediate
    truncation giving the same awards is equivalent for a greedy queue.
    """
    cuts=[F(j,2)for j in range(5)]
    count=books=tests=0
    for win in queues():
        a=len(win)
        prices=defaultdict(set)
        who=defaultdict(set)
        for b,r in win:
            prices[b,0].add(r)
            who[0].add(b)
        P=sum(r for b,r in win)
        q=sum(b==0 for b,r in win)
        y=a-q
        for rejected in [1,2]:
            n=a+rejected
            maxextra=2*n-P
            assert maxextra>=0
            # Every (integer) total compatible with some crossing <= 2.
            seen=defaultdict(set)
            for loss in combinations_with_replacement(product(range(3),range(maxextra+1)),rejected):
                total=P+sum(r for b,r in loss)
                if total>2*n:
                    continue
                z=tuple(sorted(win+loss))
                if any(len({r for b,r in z if b==i})>2 for i in range(3)):
                    continue
                books+=1
                if not any(b==0 for b,r in loss):
                    continue
                for order in orders(z):
                    for v in [a,a+1]:
                        for other in {y,n}:
                            tests+=1
                            def run(limit):
                                slots=[limit,other,0]
                                filled=[]
                                for b,r in order:
                                    if slots[b] and len(filled)<v:
                                        filled.append((b,r))
                                        slots[b]-=1
                                return tuple(sorted(filled))
                            if run(q)==win and run(q+1)!=win:
                                seen[v].add(F(total,n))
            for supply,cap,top in product([a,a+1],sorted({max(q,y),max(q+1,y)}),cuts):
                j=Issue(0,n,a,supply,4*cap)
                predicted=pivotal({0:[(top,2)]},[j],who,prices,{0:P},lambda b,j:q<cap)
                actual=max((p for p in seen[supply] if p<=top and q<cap),default=None)
                assert predicted.get(0)==actual,(win,j,top,predicted,actual)
                count+=1
    return count,books,tests

def balance():
    count=0
    for cap,a1,a2,h,k,n in product(range(1,5),range(5),range(5),range(5),range(5),range(9)):
        if max(a1,a2)>cap:
            continue
        j=Issue('j',a1+1,a1,8,4*cap)
        i=Issue('i',a2+1,a2,8,4*cap)
        got=feasible_balance({'j':j,'i':i},{0:a1+a2},{(0,'i'):a2,(0,'j'):a1},
                            {(0,'j'):h,(0,'i'):k},limit=a1+a2+n)
        expected=any(x+y==n and x+a1<cap and (not a2 or y+a2<=cap)
                     for x in range(h+1) for y in range(k+1))
        assert got(0,j)==expected
        count+=1
    return count

def local(queue,stock,room,ceil,method):
    """Queue has repeated unit bids in descending order with fixed tie keys."""
    available=[min(z,ceil) for z in room]
    active=defaultdict(Counter)
    picked=[]
    for b,p in queue:
        if available[b]>0:
            available[b]-=1
            if method=='serial':
                picked.append((b,p))
            else:
                active[p][b]+=1
    if method=='serial':
        return tuple(sorted(picked[:stock]))
    for p in sorted(active,reverse=True):
        qty=active[p]
        total=sum(qty.values())
        take=min(stock,total)
        winners={b:q*take//total for b,q in qty.items()}
        left=take-sum(winners.values())
        by=sorted(qty,key=lambda b:(-(qty[b]*take%total),b))
        for b in by[:left]:
            winners[b]+=1
        for b,k in winners.items():
            picked.extend([(b,p)]*k)
        stock-=take
    return tuple(sorted(picked))

def simulate(book,limits,supply,ceil,method):
    ix=sorted(range(len(book)),key=lambda i:-F(sum(p for b,p in book[i]),len(book[i])))
    totals=list(limits)
    start={}
    paid={}
    for i in ix:
        start[i]=tuple(totals)
        paid[i]=local(book[i],supply[i],totals,ceil[i],method)
        for b,p in paid[i]:
            totals[b]-=1
            assert totals[b]>=0
    return ix,start,paid,totals

def path_checks(reps=6000):
    rng=Random(420135)
    cnt=Counter()
    for test in range(reps):
        bids_by_issue=[]
        D=rng.randrange(2,5)
        I=range(rng.randrange(3,9))
        limits=[rng.randrange(1,9) for _ in range(D)]
        supply=[rng.randrange(0,10) for _ in I]
        ceil=[rng.randrange(1,6) for _ in I]
        for i in I:
            q=[]
            while not q:
                for b in range(D):
                    for _ in range(rng.randrange(3)):
                        q.extend([(b,rng.randrange(5))]*rng.randrange(1,4))
            rng.shuffle(q)
            bids_by_issue.append(sorted(q,key=lambda z:-z[1]))
        for method in ['serial','proportional']:
            order,start,paid,end=simulate(bids_by_issue,limits,supply,ceil,method)
            full=[i for i in I if len(bids_by_issue[i])==len(paid[i])]
            if not full or len(full)==len(I):
                continue
            cnt[method+'_paths']+=1
            short=[Issue(i,len(bids_by_issue[i]),len(paid[i]),supply[i],4*ceil[i])
                   for i in I if i not in full]
            who=defaultdict(set)
            W=Counter()
            M=Counter()
            T=Counter()
            pivots=[]
            for i in I:
                for b,p in paid[i]:
                    W[b,i]+=1
                    M[i]+=p
                    T[b,i]+=p
                    who[i].add(b)
            tab=tape_for(full,who,W,M)
            if method=='serial':
                for j in short:
                    i=j.i
                    for b in range(D):
                        h=list(start[i])
                        h[b]+=1
                        if local(bids_by_issue[i],supply[i],h,ceil[i],method)!=paid[i]:
                            pivots.append((b,i))
            recipes=['clip','spare']
            if method=='serial':
                recipes+=['serial','unrestricted']
            for rule in recipes:
                user_h=dict(enumerate(end)) if test%2 else {}
                if rule!='unrestricted':
                    cuts=thresholds(tab,short,W,M,rule,user_h)
                altered=list(bids_by_issue)
                for i in full:
                    goal=(rng.randrange(M[i]+1) if rule=='unrestricted' else
                          guard(len(bids_by_issue[i]),M[i],who[i],cuts))
                    edits=repricing({b:W[b,i] for b in who[i]},{b:T[b,i] for b in who[i]},goal)
                    new=[]
                    for b in sorted(who[i]):
                        if edits[b] is None or (test%3==0 and rng.randrange(2)):
                            new.extend((d,p)for d,p in bids_by_issue[i] if d==b)
                        else:
                            for n,r in edits[b]:
                                new.extend([(b,r)]*n)
                    altered[i]=sorted(new,key=lambda z:-z[1])
                sequence,_,final,_=simulate(altered,limits,supply,ceil,method)
                ok=all(Counter(b for b,p in paid[i])==Counter(b for b,p in final[i]) for i in I)
                if not ok:
                    cnt['unprotected_changes']+=1
                if method=='serial':
                    crosses=any(W[b,i]>0 and order.index(i)<order.index(j)
                                and sequence.index(i)>sequence.index(j)
                                for b,j in pivots for i in full)
                    assert ok==(not crosses)
                    cnt['exact_paths']+=1
                if rule!='unrestricted':
                    assert ok and all(paid[j.i]==final[j.i] for j in short)
                    cnt[method+'_guard_checks']+=1
    return dict(cnt)

def example():
    # Two books reveal the same awards and submitted quantities.
    original=[[(0,4),(1,0)],[(1,2),(0,1)]]
    changed=[[(0,0),(1,0)],original[1]]
    easy=[[(0,4),(1,0)],[(0,1),(1,0)]]
    easy_new=[changed[0],easy[1]]
    def run(book):
        return simulate(book,[2,1],[2,1],[2,2],'serial')[2]
    assert run(original)==run(easy)
    assert run(changed)[1]==((1,2),) and run(changed)[0]==((0,0),)
    assert run(easy_new)[1]==run(easy)[1] and len(run(easy_new)[0])==2

def verify():
    example()
    return dict(zip(['rate_representations','block_caps','balance_tests','public_frontiers',
                     'hidden_multisets','hidden_replays'],
                    [*identity_checks(),balance(),*oracle()]))|path_checks()

if __name__=='__main__':
    print(verify())
