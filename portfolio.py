from engine import evaluate, compare
from itertools import permutations
from dataclasses import replace
import pandas as pd

def economics(result,cost):
    cash=0; payback=None
    for r in result['rows']:
        cash+=r['cash']
        if r['day']>=result['delay'] and cash>=0 and payback is None: payback=r['day']
    return {'NPV':result['npv'],'ROI (%)':100*cash/cost if cost else None,'Payback day':payback,'Undiscounted net cash':cash}

def schedule(wells, rigs, horizon):
    # Exact enumeration of order and assignment for up to six jobs, identical rigs.
    if not 1<=rigs<=6 or len(wells)>6: raise ValueError('Up to six jobs and six rigs')
    # Cache every feasible integer start; include no-job option by testing subsets.
    names=list(wells); cache={n:{d:evaluate(w,d,horizon)['npv'] for d in range(min(sum(x.duration for x in wells.values())+1,horizon-w.duration))} for n,w in wells.items()}
    best=(0,[])
    def visit(remaining,available,rows,total):
        nonlocal best
        if total>best[0]: best=(total,rows[:])
        for n in remaining:
            w=wells[n]; seen=set()
            for rig,start in enumerate(available):
                if start in seen or start not in cache[n]: continue
                seen.add(start); val=cache[n][start]
                if val<=0: continue
                a=available[:]; a[rig]=start+w.duration
                visit([x for x in remaining if x!=n],a,rows+[{'Well':n,'Rig':rig+1,'Start':start,'Finish':start+w.duration,'NPV':val}],total+val)
    visit(names,[0]*rigs,[],0)
    return best

def sensitivity(well,delay,horizon):
    rows=[]
    for name,field,values in [('Netback','netback',[well.netback*.8,well.netback,well.netback*1.2]),('Restored rate','restored_rate',[well.restored_rate*.8,well.restored_rate,well.restored_rate*1.2]),('Success probability','success_probability',[max(0,well.success_probability-.15),well.success_probability,min(1,well.success_probability+.15)]),('Cost','intervention_cost',[well.intervention_cost*.8,well.intervention_cost,well.intervention_cost*1.2])]:
        for label,v in zip(['Low','Base','High'],values):
            a=compare(replace(well,**{field:v}),delay,horizon)
            rows.append({'Factor':name,'Case':label,'Input':v,'Immediate NPV':a['immediate']['npv'],'Delay penalty':a['npv_penalty']})
    return pd.DataFrame(rows)
