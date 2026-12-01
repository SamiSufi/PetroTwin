import pandas as pd
BBL_PER_SM3=6.28981

def load_history(file):
    d=pd.read_excel(file,sheet_name='Daily Production Data')
    d=d.loc[d.FLOW_KIND.eq('production')].copy()
    d=d.rename(columns={'DATEPRD':'date','NPD_WELL_BORE_NAME':'well','BORE_OIL_VOL':'oil_bbl','BORE_WAT_VOL':'water_bbl','BORE_GAS_VOL':'gas_sm3','ON_STREAM_HRS':'hours'})
    d['date']=pd.to_datetime(d.date,errors='coerce')
    for col in ['oil_bbl','water_bbl']:
        d[col]=pd.to_numeric(d[col],errors='coerce').where(lambda x:x>=0)*BBL_PER_SM3
    d=d.dropna(subset=['date','well']).sort_values('date')
    if d.duplicated(['well','date']).any(): raise ValueError('Duplicate well/date records require review.')
    wells=d.groupby('well').oil_bbl.max(); d=d[d.well.isin(wells[wells>0].index)]
    for col in ['gas_sm3','hours']:
        d[col]=pd.to_numeric(d[col],errors='coerce').where(lambda x:x>=0)
    return d[['date','well','oil_bbl','water_bbl','gas_sm3','hours']]

def summarize(h,end,window):
    x=h.loc[(h.date<=end)&(h.date>end-pd.Timedelta(days=window)),'oil_bbl'].dropna()
    if x.empty: raise ValueError('No reported oil rates in this window. Choose another date.')
    return {'rate':x.mean(),'count':len(x)}
