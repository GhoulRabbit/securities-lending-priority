"""Sharp bounds within the relaxed serial model of the paper.
All rates are excess basis points, including those in the winning ladders.
A balance box bounds legacy par, separately for each dealer. Missing means zero.
"""
from collections import Counter, defaultdict
from fractions import Fraction as F

def feasible_balance(issues, totals, won, max_old, limit=5000):
    """Largest individual old positions consistent with today's positive awards.
    Only winners enter the new-loan counterfactual. No new award implies that the
    issue cap may have fallen below an inherited position.
    """
    edge=Counter()
    row=Counter()
    for (b,i),n in max_old.items():
        if b not in totals:
            continue
        if won.get((b,i),0):
            n=min(n,issues[i].t//4-won[b,i])
        assert n>=0
        edge[b,i]=n
        row[b]+=n
    def eligible(b,j):
        residue=j.t//4-won.get((b,j.i),0)-1
        aggregate=limit-totals[b]
        assert aggregate>=0
        z=edge[b,j.i]
        return residue>=0 and row[b]-z+min(z,residue)>=aggregate
    return eligible

def pivotal(tape,short,who,prices,premiums,eligible):
    """Highest attainable pivotal short priority for each full-issue winner.
    'eligible' tests exhaustion of the row and a spare local unit jointly.
    """
    ceiling={b:min(a for a,n in z) for b,z in tape.items()}
    out={}
    for j in short:
        if j.v==0:
            continue
        i=j.i
        others={b:min(prices[b,i]) for b in who.get(i,())}
        scarce=j.v==j.a
        low=min(others.values()) if scarce else 0
        for b,t in ceiling.items():
            if not eligible(b,j):
                continue
            if scarce and not any(d!=b and p==low for d,p in others.items()):
                continue
            # With two occupied levels the new lot must join the lower level.
            a=others.get(b)
            m=a if a is not None and len(prices[b,i])==2 else low
            total=j.s*t.numerator//t.denominator
            if j.s-j.a==1 and a is not None:
                total=min(total,premiums[i]+a)
            if total>=premiums[i]+m:
                out[b]=max(out.get(b,F(-1)),F(total,j.s))
    return out

def retained(n,p,users,pivots):
    bound=max((pivots.get(b,F(-1)) for b in users))
    return min(p,max(0,1+n*bound.numerator//bound.denominator))

def intact_blocks(lines,limit):
    """Highest feasible reduction with all disclosed line sizes fixed.
    Each pair is (size, original excess rate). Uses bounded subset sums.
    """
    if limit==0:
        return 0
    costs=sum(n*k for n,k in lines)
    assert 0<limit<=costs
    if limit==costs:
        return limit
    # Keep the smaller side of the knapsack when the requested saving is large.
    target=costs-limit
    high=limit if limit<=target else min(costs,target+max(n for n,k in lines if k))
    mask=(1<<(high+1))-1
    states=1
    for n,k in lines:
        step=1
        while k:
            part=min(step,k)
            if part*n<=high:
                states|=(states<<(part*n))&mask
            step*=2
            k-=part
    if high==limit and limit<=target:
        return states.bit_length()-1
    tail=states>>target
    assert tail
    return costs-(target+(tail&-tail).bit_length()-1)
