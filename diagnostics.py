"""Historical diagnostics; no causal intervention inference."""
import math
import statistics
import pandas as pd

def analyze(h, end, window):
    end=pd.Timestamp(end)
    x=h.loc[(h.date<=end)&(h.date>end-pd.Timedelta(days=window))].copy().sort_values('date')
    paired=x.dropna(subset=['oil_bbl','water_bbl'])
    liquid=paired.oil_bbl+paired.water_bbl
    x['water_cut_pct']=100*x.water_bbl/(x.oil_bbl+x.water_bbl).where(lambda v:v>0)
    wc=100*paired.water_bbl.sum()/liquid.sum() if liquid.sum()>0 else None
    # Count only explicitly reported zero-oil days; gaps split events.
    zero=x.loc[x.oil_bbl.eq(0),'date']
    groups=zero.diff().ne(pd.Timedelta(days=1)).cumsum()
    events=[(g.min().date(),g.max().date(),len(g)) for _,g in zero.groupby(groups)]
    pos=x.loc[x.oil_bbl.gt(0)]
    decline=r2=None
    if len(pos)>=14 and (pos.date.max()-pos.date.min()).days>=30:
        t=((pos.date-pos.date.min()).dt.days/365).tolist(); y=[math.log(v) for v in pos.oil_bbl]
        mt=statistics.mean(t); my=statistics.mean(y)
        slope=sum((a-mt)*(b-my) for a,b in zip(t,y))/sum((a-mt)**2 for a in t)
        ss=sum((b-my)**2 for b in y)
        if ss>0:
            r2=1-sum((b-my-slope*(a-mt))**2 for a,b in zip(t,y))/ss
            decline=-100*slope
    return dict(frame=x,water_cut=wc,events=events,zero_days=len(zero),positive_days=len(pos),decline=decline,r2=r2,recovery=float(pos.oil_bbl.quantile(.75)) if len(pos)>=14 else None)
