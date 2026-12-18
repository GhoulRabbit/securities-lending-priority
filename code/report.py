"""Aggregate outcomes only. Values are in nominal dollars, rounded once per cell."""
from collections import defaultdict,Counter
from fractions import Fraction as F
from decimal import Decimal,localcontext
from pathlib import Path
import json,csv

def fmt(x,n=2):
    with localcontext() as ctx:
        ctx.prec=45
        y=Decimal(x.numerator)/Decimal(x.denominator)
        return f'{y:.{n}f}'

def table(out,key,records):
    with (out/(key+'.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(records[0].keys()),lineterminator='\n')
        w.writeheader()
        w.writerows(records)

def dump(out,key,d):
    (out/(key+'.json')).write_text(json.dumps(d,indent=2,sort_keys=True)+'\n',encoding='utf8',newline='\n')

def value(x,k='spare',price='price'):
    return x[k]*x['days']*x[price]/36000

def emit(out,rows,days,excluded,totals,checks):
    out.mkdir(exist_ok=True,parents=True)
    day={x['d']:x for x in days}
    data=defaultdict(list)
    for x in rows:
        data[x['day']].append(x)
    assert set(data)==set(day)
    keys=['premium','blank','clip','spare','lot','sharp','blocks','onebp','continuous','margin',
          'coarse','past','plus','clipplus','lotplus','box','one','payer']
    def v(z,k='spare',p='price'):
        return sum((value(x,k,p) for x in z),F(0))
    def ratio(a,b):
        return fmt(100*F(a,b),4) if b else ''
    baseline=v(rows,'premium')
    entire=sum(u['extra'] for u in days)
    a=[]
    for k in keys:
        cash=v(rows,k)
        a.append(dict(method=k,positive=sum(x[k]>0 for x in rows),
                   to_floor=sum(x[k]==x['premium'] for x in rows),
                   bp_million=sum(x[k] for x in rows),dollars=fmt(cash),
                   lower=fmt(v(rows,k,'lower_price')),upper=fmt(v(rows,k,'upper_price')),
                   pct_full=ratio(cash,baseline),pct_all=ratio(cash,F(entire,36000))))
    table(out,'cuts',a)
    daily=[]
    for date,z in sorted(data.items()):
        t=day[date]
        a=dict(date=date,dealers=t['dealers'],issues=t['issues'],full=t['full'],short=t['short'],
               spare_supply=t['spare_supply'],sold_out=t['tight'],no_supply=t['zero_supply'],
               premium_full=len(z),legacy_discrepancies=t['under'])
        a.update({k:fmt(v(z,k)) for k in ['premium','clip','spare','blocks','sharp','box','payer']})
        a.update(scheduled=fmt(F(t['scheduled'],36000)),all_premium=fmt(F(t['extra'],36000)))
        daily.append(a)
    table(out,'daily',daily)
    groups=[]
    def ag(section,z):
        top=v(z,'premium')
        val=v(z)
        groups.append(dict(group=section,dates=len({x['day'] for x in z}),
                  issues=len(z),par_mn=sum(x['q'] for x in z),
                  positive=sum(x['spare']>0 for x in z),floor=sum(x['spare']==x['premium'] for x in z),
                  full_premium=fmt(top),covered=fmt(val),percent=ratio(val,top),
                  left=fmt(top-val),serial=fmt(v(z,'sharp')),box=fmt(v(z,'box')),
                  blocks=fmt(v(z,'blocks')),clip=fmt(v(z,'clip'))))
    ag('all',rows)
    for year in ['2021','2022','2023','2024']:
        ag(year,[x for x in rows if x['day'][:4]==year])
    for n,f in [
      ('no_short',lambda x:day[x['day']]['short']==0),
      ('only_zero',lambda x:0==day[x['day']]['active_short']<day[x['day']]['short']),
      ('spare_no_tight',lambda x:0<day[x['day']]['active_short'] and not day[x['day']]['tight']),
      ('has_tight',lambda x:day[x['day']]['tight']),
      ('any_nonzero',lambda x:day[x['day']]['active_short']),
      ('one_winner',lambda x:x['bidders']==1),
      ('many_winners',lambda x:x['bidders']>1),
      ('one_payer',lambda x:x['only_own']),('multiple_payers',lambda x:not x['only_own']),
      ('floor_cowinner',lambda x:x['at_floor']),
      ('all_pay_premium',lambda x:not x['at_floor']),
      ('affected_by_floor_winner',lambda x:x['payer']>x['spare']),
      ('has_zero_tail',lambda x:x['deferred']),
      ('no_zero_tail',lambda x:not x['deferred']),
      ('bill',lambda x:x['category']=='B'),
      ('other',lambda x:x['category']!='B'),
      ('treasuries_only',lambda x:x['category'] in ('B','T','TF','TII')),
      ('one_day',lambda x:x['days']==1),('more_days',lambda x:x['days']>1),
      ('no_late_on_issue',lambda x:not x['late']),('no_late_on_day',lambda x:not day[x['day']]['active_late']),
      ('late_on_issue',lambda x:x['late']),('before_2024',lambda x:x['day']<'2024'),
      ('2024_full_grid',lambda x:'2024'<=x['day'] and day[x['day']]['tight']),
      ('cut_capped',lambda x:0<x['spare']<x['premium']),('no_cut',lambda x:0==x['spare'])]:
        ag(n,[x for x in rows if f(x)])
    for axis,score in [('premium',lambda x:x['price']*x['premium']*x['days']),
                       ('cut',lambda x:value(x)),('gap',lambda x:value(x,'premium')-value(x))]:
        order=sorted(data,key=lambda z:sum(score(x) for x in data[z]),reverse=True)
        for n in [1,5,10,20]:
            excluded_dates=set(order[:n])
            ag(f'without_top_{n}_'+axis,[x for x in rows if x['day'] not in excluded_dates])
    table(out,'segments',groups)
    table(out,'exclusions',[dict(date=d,reason=v,loan_lines=k)for d,v,k in excluded])
    band=[]
    for k1,k2 in [('clip','blank'),('spare','clip'),('lot','spare'),('sharp','lot'),
                  ('box','sharp'),('plus','spare'),('spare','blocks'),('spare','continuous'),
                  ('payer','spare'),('one','spare'),('spare','coarse'),('spare','margin')]:
        z=[x for x in rows if x[k1]>x[k2]]
        assert all(x[k1]>=x[k2] for x in rows)
        band.append(dict(difference=k1+'-'+k2,cells=len(z),dates=len({x['day']for x in z}),
                         bp_million=sum(x[k1]-x[k2] for x in z),dollars=fmt(v(z,k1)-v(z,k2))))
    table(out,'differences',band)
    profile=dict(totals)
    for k in ['days','loan_lines','issues','dealers','under','past_slack','plus_slack','short','tight',
              'spare_supply','zero_supply','asked','par','full','full_par','full_bids','full_positive',
              'prem_par','positive_loan_lines','floor_only','active_late','total_late_par','bps_premium']:
        profile[k]=sum(t[k]for t in days)
    for k in ['scheduled','ground','extra','prem_missed','line_late']:
        profile[k]=fmt(F(sum(t[k] for t in days),36000))
    assert sum(t['extra']-t['prem_missed'] for t in days)==sum(x['fee'] for x in rows)
    assert len(rows)==profile['full_positive']
    profile.update(max_new_mn=max(t['max_dealer']for t in days),
              affected_dealer_issue=sum(x['active']for x in rows),
              outside_mid=sum(not(x['lower_price']<=F(x['y'],x['q'])<=x['upper_price']) for x in rows),
              zero_width=sum(x['lower_price']==x['upper_price'] for x in rows),
              baseline_from_lines=fmt(F(sum(x['fee'] for x in rows),36000)),
              full_at_par=fmt(F(sum(x['days']*x['premium'] for x in rows)*10000,36000)),
              cut_at_par=fmt(F(sum(x['days']*x['spare']for x in rows)*10000,36000)),
              pct_scheduled=ratio(v(rows),F(sum(t['scheduled']for t in days),36000)))
    dump(out,'sample',profile)
    dump(out,'checks',checks)
    return profile
