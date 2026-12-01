import streamlit as st
import pandas as pd
from engine import Well, compare
st.set_page_config(page_title='PetroTwin',layout='wide')
st.title('PetroTwin | Intervention timing lab')
st.caption('v0.2 • Historical production + educational intervention scenarios')
source=st.sidebar.radio('Production input source',['Manual scenario','Volve Excel upload'])
q_default=1200.0
well_key='manual'
if source=='Volve Excel upload':
    upload=st.file_uploader('Upload Volve production data.xlsx',type=['xlsx'])
    if upload is None:
        st.info('Upload the original Volve workbook to explore historical wells.')
        st.stop()
    from history import load_history, summarize
    try:
        history=load_history(upload)
        well=st.selectbox('Historical producing well',sorted(history.well.unique()))
        h=history[history.well==well].copy()
        end=st.date_input('Historical reference date',value=h.date.max().date(),min_value=h.date.min().date(),max_value=h.date.max().date(),key=well)
        window=st.selectbox('Rate estimation window (calendar days)',[30,90,180],index=1)
        summary=summarize(h,pd.Timestamp(end),window)
    except Exception as exc:
        st.error(str(exc)); st.stop()
    q_default=float(summary['rate']); well_key=f'{well}-{end}-{window}'
    st.subheader('Historical production')
    st.metric('Mean reported daily oil (bbl/day)',f'{q_default:,.0f}')
    st.caption(f"{summary['count']} reported days of {window}; zeros included, missing values excluded. Historical reference, not a current operating rate.")
    st.line_chart(h.set_index('date')[['oil_bbl','water_bbl']])
    st.caption('Daily reported oil and water volumes in barrels; converted from standard cubic metres using 6.28981 bbl/Sm³.')
    st.warning('Only the baseline rate comes from historical data. Restored rate, decline, costs and intervention success remain scenario assumptions.')

with st.sidebar:
    q=st.number_input('Current oil rate (bbl/day)',0.0,value=q_default,key='q-'+well_key,step=10.0)
    r=st.number_input('Restored oil rate (bbl/day)',0.0,value=2100.0)
    d=st.slider('Annual nominal decline (%)',0,100,20)
    p=st.slider('Success probability (%)',0,100,85)
    n=st.number_input('Netback (USD/bbl)',0.0,value=50.0)
    c=st.number_input('Intervention cost (USD)',0.0,value=250000.0)
    dur=st.slider('Intervention downtime (days)',0,60,5)
    disc=st.slider('Annual discount rate (%)',0,50,10)
    delay=st.slider('Delay (days)',0,180,15)
    horizon=st.slider('Evaluation horizon (days)',365,1825,365)
w=Well(q,r,d/100,p/100,n,c,dur,disc/100)
a=compare(w,delay,horizon)
cols=st.columns(3)
cols[0].metric('Immediate incremental NPV',f"${a['immediate']['npv']:,.0f}")
cols[1].metric('Delayed incremental NPV',f"${a['delayed']['npv']:,.0f}")
cols[2].metric('NPV penalty of delay',f"${a['npv_penalty']:,.0f}")
st.metric('Horizon production difference (bbl)',f"{a['volume_difference']:,.0f}")
f=pd.DataFrame(a['immediate']['rows']).set_index('day'); g=pd.DataFrame(a['delayed']['rows']).set_index('day')
st.line_chart(pd.DataFrame({'No intervention':f.baseline,'Immediate intervention':f.expected,'Delayed intervention':g.expected}))
st.caption('Expected oil rates (bbl/day). Volume difference is horizon-dependent, not permanent reserve loss. Negative penalty means delay improves modelled NPV.')
st.download_button('Export scenario CSV',pd.DataFrame({'day':f.index,'baseline_bbl_day':f.baseline.values,'immediate_bbl_day':f.expected.values,'delayed_bbl_day':g.expected.values}).to_csv(index=False),'scenario.csv','text/csv')
st.warning('Not validated for operational decisions. Assumes exponential decline, zero production during intervention, constant netback, and unsuccessful intervention returns to baseline. No reservoir physics or rig constraints yet.')
