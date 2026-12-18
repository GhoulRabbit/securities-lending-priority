"""Allocation-preserving repricing of fully served issues.
All priorities here are expressed as basis points ABOVE the reserve.
Use fractions for the order statistics and the attainable score grid.
"""
from collections import defaultdict
from fractions import Fraction as F

NONE=F(-1)
def trim(s, h):
    """Largest grid value n/s weakly below h, for nonnegative h."""
    return F((s*h.numerator)//h.denominator,s)

def room(mode, short, w):
    """Number of potential extra lots needed to insulate d at a short issue."""
    u=short.s-short.a
    if not short.v:return 0
    if mode=='blind':return u
    g=max(0,min(u,(short.t+3)//4-w))
    if mode=='clip':return g
    if mode=='serial' or short.a<short.v:return min(g,1)
    assert mode=='spare'
    return g

def thresholds(tape, shorts, won, premiums, mode, h, *, eps=F(0)):
    """tape[d] lists (exact full score, full lots), including the current issue.
    Return triples (short total, min possible short score, upper rank bound).
    None as the upper bound means that all higher scores remain possible.
    eps is a pairwise order slack. If A precedes B, score(A)+eps >= score(B).
    """
    cuts=defaultdict(list)
    for b in sorted(tape):
        rows=sorted(tape[b])
        for j in shorts:
            need=room(mode,j,won.get((b,j.i),0))-h.get(b,0)
            if need<=0:continue
            upper=None
            for y,v in rows:
                need-=v
                if need<=0:
                    upper=y+eps
                    break
            low=F(premiums[j.i],j.s)
            if upper is None or low<=upper:
                cuts[b].append((j.s,low,upper))
    return cuts

def guard(q,mass,users,cuts,*,grid=True,eps=F(0)):
    """Minimum retained excess bp-lots to clear the crossing tests."""
    if not mass:return 0
    before=F(mass,q)
    worst=NONE
    for b in users:
        for s,low,top in cuts.get(b,()):
            high=before+eps
            if top is not None:high=min(high,top)
            if low>high:continue
            p=trim(s,high) if grid else high
            worst=max(worst,p+eps)
    if worst==NONE:return 0
    return min(mass,1+(worst.numerator*q)//worst.denominator)

def tape_for(full,who,won,P):
    t=defaultdict(list)
    for i in full:
        score=F(P[i],sum(won[b,i] for b in who[i]))
        for b in who[i]:t[b].append((score,won[b,i]))
    return t

def bids(n,z):
    """One or two adjacent integer spreads, preserving n lots and total spread z."""
    assert n>0 and z>=0
    a,b=divmod(z,n)
    return [(n-b,a)]+([(b,a+1)] if b else [])

def repricing(qty,pre,keep):
    """A common feasible profile, with unchanged subsets also permitted.
    Lower high expenditure first, using the label only as a tiebreaker.
    """
    save=sum(pre.values())-keep
    assert save>=0
    result={}
    for b in sorted(qty,key=lambda k:(-pre[k],k)):
        take=min(pre[b],save)
        save-=take
        new=pre[b]-take
        result[b]=bids(qty[b],new) if take else None
        if take:
            assert sum(a*r for a,r in result[b])==new
            assert sum(a for a,_ in result[b])==qty[b]
    assert save==0
    return result
