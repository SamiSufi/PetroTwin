"""Educational intervention economics model; rates in bbl/day, time in days."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Well:
    current_rate: float = 1200
    restored_rate: float = 2100
    decline_annual: float = .20
    success_probability: float = .85
    netback: float = 50
    intervention_cost: float = 250000
    duration: int = 5
    discount_annual: float = .10
    exponent: float = 0.0

    def __post_init__(self):
        for x in (self.current_rate,self.restored_rate,self.decline_annual,self.netback,self.intervention_cost,self.discount_annual):
            if not math.isfinite(x) or x < 0: raise ValueError('Inputs must be finite and nonnegative')
        if not 0 <= self.exponent <= 1: raise ValueError("Exponent must be 0 to 1")
        if not 0 <= self.success_probability <= 1: raise ValueError('Probability must be between zero and one')
        if not isinstance(self.duration,int) or self.duration < 0: raise ValueError('Duration must be a nonnegative integer')

def factor(d,t,b=0):
    return math.exp(-d*t/365) if b==0 else (1+b*d*t/365)**(-1/b)

def evaluate(well: Well, delay: int, horizon: int = 365):
    if not isinstance(delay,int) or not isinstance(horizon,int) or delay < 0 or horizon <= 0 or delay + well.duration >= horizon:
        raise ValueError('Require integer days and intervention completion before horizon')
    rows=[]
    for day in range(horizon):
        decline=factor(well.decline_annual,day,well.exponent)
        baseline=well.current_rate*decline
        if day < delay: expected=baseline
        elif day < delay+well.duration: expected=0.0
        else:
            restored=well.restored_rate*factor(well.decline_annual,day-delay-well.duration,well.exponent)
            expected=well.success_probability*restored+(1-well.success_probability)*baseline
        discount=(1+well.discount_annual)**(-day/365)
        incremental=(expected-baseline)*well.netback
        cash=incremental-(well.intervention_cost if day==delay else 0)
        rows.append(dict(day=day,baseline=baseline,expected=expected,incremental_bbl=expected-baseline,discounted_cash=cash*discount,cash=cash))
    return dict(delay=delay,incremental_bbl=sum(r['incremental_bbl'] for r in rows),npv=sum(r['discounted_cash'] for r in rows),rows=rows)

def compare(well: Well, delay: int, horizon: int=365):
    now=evaluate(well,0,horizon); later=evaluate(well,delay,horizon)
    return dict(immediate=now,delayed=later,volume_difference=now['incremental_bbl']-later['incremental_bbl'],npv_penalty=now['npv']-later['npv'])
