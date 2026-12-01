import io
import pandas as pd
import streamlit as st
import altair as alt
from engine import Well, compare, factor
from history import load_history, summarize
from diagnostics import analyze
from portfolio import economics, schedule, sensitivity
from dataclasses import replace
st.set_page_config(page_title='PetroTwin | Engineering Studio',layout='wide')
st.title('PetroTwin | Engineering Studio')
st.caption('v1.0 • Historical analytics · Intervention economics · Multi-well scheduling')
@st.cache_data
def read_workbook(raw): return load_history(io.BytesIO(raw))
source=st.sidebar.radio('Data source',['Manual scenario','Volve Excel upload'])
history=None; h=None; diag=None; q0=1200.; key='manual'; end=None; window=90
if source=='Volve Excel upload':
    upload=st.sidebar.file_uploader('Volve production data.xlsx',type=['xlsx'])
    if upload is None: st.info('Upload the original Volve workbook in the sidebar.'); st.stop()
    try:
        history=read_workbook(upload.getvalue()); name=st.sidebar.selectbox('Well',sorted(history.well.unique())); h=history[history.well==name]
        end=st.sidebar.date_input('Historical reference date',h.date.max().date(),min_value=h.date.min().date(),max_value=h.date.max().date()); window=st.sidebar.selectbox('History window (days)',[30,90,180,365],index=1)
        q0=float(summarize(h,pd.Timestamp(end),window)['rate']); diag=analyze(h,end,window); key=f'{name}-{end}-{window}'
    except Exception as e: st.error(str(e)); st.stop()
with st.sidebar:
    st.subheader('Scenario assumptions')
    q=st.number_input('Baseline oil (bbl/day)',min_value=0.,value=q0,key='q'+key)
    use_rec=st.checkbox('Use historical positive-day P75 as restored rate',disabled=diag is None or diag['recovery'] is None)
    r0=diag['recovery'] if use_rec and diag and diag['recovery'] is not None else 2100.
    r=st.number_input('Restored oil (bbl/day)',min_value=0.,value=float(r0),key=f'r{key}{r0}')
    fit_ok=diag is not None and diag['decline'] is not None and 0<=diag['decline']<=100 and diag['r2']>=.5
    use_fit=st.checkbox('Use historical exponential decline fit',disabled=not fit_ok)
    d0=float(diag['decline']) if fit_ok and use_fit else 20.
    d=st.number_input('Nominal annual decline (%)',0.,100.,d0,key=f'd{key}{d0}')
    model=st.selectbox('Decline model',['Exponential','Hyperbolic','Harmonic']); b=0. if model=='Exponential' else 1. if model=='Harmonic' else st.slider('Arps b',.05,.95,.5)
    p=st.slider('Success probability (%)',0,100,85); net=st.number_input('Netback (USD/bbl)',0.,value=50.); cost=st.number_input('Cost (USD)',0.,value=250000.); dur=st.slider('Downtime (days)',1,60,5); disc=st.slider('Discount rate (%)',0,50,10); delay=st.slider('Delay (days)',0,180,15); horizon=st.slider('Horizon (days)',365,1825,365)
w=Well(q,r,d/100,p/100,net,cost,dur,disc/100,b); a=compare(w,delay,horizon)
st.warning('Educational scenario model, not field-validated. Historical observations do not establish intervention causality or future success.')
analytics, forecast, econ, multi, plan, sens, report=st.tabs(['Production & diagnostics','Forecast','Economics','Well ranking','Rig schedule','Sensitivity','Reports'])
with analytics:
    if h is None: st.info('Select Volve Excel upload for historical analytics.')
    else:
        x=diag['frame']; cols=st.columns(4); cols[0].metric('Mean reported oil',f'{q0:,.0f} bbl/d'); cols[1].metric('Water cut','N/A' if diag['water_cut'] is None else f"{diag['water_cut']:.1f}%"); cols[2].metric('Zero-oil days',diag['zero_days']); cols[3].metric('Zero-oil episodes',len(diag['events']))
        st.line_chart(h[h.date<=pd.Timestamp(end)].set_index('date')[['oil_bbl','water_bbl']]); st.line_chart(h[h.date<=pd.Timestamp(end)].set_index('date')['gas_sm3']); st.caption('Gas in Sm³/day; liquids in bbl/day. Missing values excluded.')
        st.altair_chart(alt.Chart(x).mark_line().encode(x='date:T',y=alt.Y('water_cut_pct:Q',scale=alt.Scale(domain=[0,100]),title='Water cut (%)')),use_container_width=True)
        pair=x.dropna(subset=['gas_sm3','oil_bbl']); oil=pair.oil_bbl.sum(); st.metric('Volume-weighted GOR (scf/bbl)','N/A' if oil<=0 else f'{pair.gas_sm3.sum()*35.3147/oil:,.0f}')
        st.write('Exponential log-rate fit:',diag['decline'],'%/yr; R²:',diag['r2']); st.write('Positive-day P75 benchmark (bbl/day):',diag['recovery']); st.dataframe(pd.DataFrame(diag['events'],columns=['Start','End','Reported days'])); st.caption('Zero-oil episodes are not confirmed shutdowns. Fit excludes zero days; operating hours are not normalised. P75 is not a recovery prediction.')
f=pd.DataFrame(a['immediate']['rows']).set_index('day'); g=pd.DataFrame(a['delayed']['rows']).set_index('day'); curves=pd.DataFrame({'Baseline':f.baseline,'Immediate':f.expected,'Delayed':g.expected})
with forecast:
    st.subheader(f'{model} decline scenarios'); st.line_chart(curves); st.metric('Horizon production difference (bbl)',f"{a['volume_difference']:,.0f}"); st.caption('Expected rates, not permanent reserve loss. Hyperbolic and harmonic use user-selected decline parameters, not fitted values.')
with econ:
    c1,c2,c3=st.columns(3); c1.metric('Immediate NPV',f"${a['immediate']['npv']:,.0f}"); c2.metric('Delayed NPV',f"${a['delayed']['npv']:,.0f}"); c3.metric('Delay penalty',f"${a['npv_penalty']:,.0f}"); st.dataframe(pd.DataFrame([economics(a['immediate'],cost),economics(a['delayed'],cost)],index=['Immediate','Delayed'])); st.caption('Incremental cash relative to no intervention; ROI undiscounted; payback is first nonnegative cumulative cash after start.')
with multi:
    st.caption('Shared cost, downtime, netback, success and decline assumptions. All wells use the same historical reference date. P75 restored rates are editable screening proxies.')
    rows=[]
    if history is not None:
        for nm in sorted(history.well.unique()):
            hh=history[history.well==nm]
            try: ss=summarize(hh,pd.Timestamp(end),window); dd=analyze(hh,end,window)
            except ValueError: continue
            if dd['recovery'] is not None and ss['count']>=.8*window:
                rows.append({'Well':nm,'Baseline':float(ss['rate']),'Restored':dd['recovery'],'Cost':cost,'Days':dur})
    else: rows=[{'Well':'Manual A','Baseline':q,'Restored':r,'Cost':cost,'Days':dur}]
    wells={}; ranked=pd.DataFrame(); jobs=pd.DataFrame(); total=0
    if rows:
        edited=st.data_editor(pd.DataFrame(rows),disabled=['Well'],hide_index=True,key='portfolio'+key,column_config={c:st.column_config.NumberColumn(min_value=0 if c!='Days' else 1,max_value=60 if c=='Days' else None,step=1 if c=='Days' else None) for c in ['Baseline','Restored','Cost','Days']})
        results=[]
        try:
            for _,row in edited.iterrows():
                ww=replace(w,current_rate=float(row.Baseline),restored_rate=float(row.Restored),intervention_cost=float(row.Cost),duration=int(row.Days)); wells[row.Well]=ww; z=compare(ww,delay,horizon); results.append({'Well':row.Well,'Immediate NPV':z['immediate']['npv'],'Delay penalty':z['npv_penalty'],'Volume difference':z['volume_difference']})
            ranked=pd.DataFrame(results).sort_values('Delay penalty',ascending=False); st.dataframe(ranked,hide_index=True); st.caption('Ranking is a screening metric, not a technical recommendation. Wells without adequate history are excluded.')
        except Exception as e: st.error(str(e)); wells={}
    else: st.info('No wells meet the coverage and positive-day thresholds at this date.')
with plan:
    rigs=st.slider('Identical available rigs',1,3,1)
    st.caption('Nonpreemptive jobs, all available on day zero, one rig per job, no mobilisation gaps. Optimises total incremental NPV over no-idle sequences; nonpositive jobs may be omitted. No safety or equipment compatibility constraints.')
    if wells:
        total,assignment=schedule(wells,rigs,horizon); jobs=pd.DataFrame(assignment); st.metric('Scheduled portfolio NPV',f'${total:,.0f}'); st.write('Not scheduled:',', '.join(set(wells)-set(jobs.Well if not jobs.empty else [])) or 'None')
        if not jobs.empty: st.dataframe(jobs,hide_index=True); st.altair_chart(alt.Chart(jobs).mark_bar().encode(x=alt.X('Start:Q',title='Day'),x2='Finish:Q',y='Well:N',color='Rig:N'),use_container_width=True)
with sens:
    table=sensitivity(w,delay,horizon); st.dataframe(table,hide_index=True); st.altair_chart(alt.Chart(table).mark_bar().encode(x='Delay penalty:Q',y='Factor:N',color='Case:N',yOffset='Case:N'),use_container_width=True); st.caption('One-at-a-time deterministic sensitivity, not a probability distribution.')
with report:
    st.download_button('Download forecast CSV',curves.to_csv(),'forecast.csv'); st.download_button('Download sensitivity CSV',table.to_csv(index=False),'sensitivity.csv')
    if not ranked.empty: st.download_button('Download well ranking CSV',ranked.to_csv(index=False),'ranking.csv')
    if not jobs.empty: st.download_button('Download schedule CSV',jobs.to_csv(index=False),'schedule.csv')
    text=f'PetroTwin v1.0 | Educational scenario\nSource: {source} | {key}\nInputs: {w}\nDelay: {delay} days | Horizon: {horizon} days\nImmediate NPV: {a["immediate"]["npv"]:,.2f}\nDelayed NPV: {a["delayed"]["npv"]:,.2f}\nDelay penalty: {a["npv_penalty"]:,.2f}\nPortfolio NPV: {total:,.2f}\nNot field validated. No causal or operational claims.'; st.text(text); st.download_button('Download engineering summary',text,'report.txt')
