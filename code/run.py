"""Run with ordinary Python (assertions enabled), from any directory."""
import argparse
from pathlib import Path
from source import BASE,acquire
from est import compute
from audit import independent
from verify import verify
from report import emit,dump
from shares import share
from timing import timing

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cache',type=Path,default=BASE.parent/'soma-raw')
    p.add_argument('--out',type=Path,default=BASE/'results')
    p.add_argument('--offline',action='store_true')
    p.add_argument('--strict',action='store_true')
    a=p.parse_args()
    if not __debug__:
        raise SystemExit('Run without -O to enable the audit.')
    data,ops,books=acquire(a.cache,a.offline,a.strict)
    totals=dict(raw_dates=len(data),raw_operations=sum(map(len,ops.values())),
                raw_lines=sum(map(len,data.values())),raw_issues=sum(map(len,books.values())))
    rows,days,excluded=compute(data,ops,books)
    print('Retained',len(days),'days and',len(rows),'positive full markets',flush=True)
    checks=independent(data,books,rows,days)
    checks.update(verify())
    print(checks,flush=True)
    summary=emit(a.out,rows,days,excluded,totals,checks)
    print('Scheduled dollars:',summary['scheduled'])
    allocation=share(data,rows,a.out)
    dump(a.out,'joint',allocation)
    print(allocation)
    print(timing(data,books,rows,a.out))
