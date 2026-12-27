import streamlit as st
import pandas as pd
from pathlib import Path

st.set_page_config(page_title='Zippto Night Owl | Decision Dashboard',layout='wide')
st.title('Zippto Night Owl — Night Delivery Economics')
st.caption('Decision dashboard | Launch cohort: 28 Sep 2026 onward | IST | Delivered, deduplicated, non-test orders')
P=Path(__file__).parent/'outputs'
df=pd.read_csv(P/'cleaned_launch_orders.csv',parse_dates=['ts_ist','date'])
ass=pd.read_csv(Path(__file__).parent/'data'/'experiment_assignment.csv')
df=df.merge(ass[['customer_id','experiment_group']],on='customer_id',how='left')
df['week']=df.ts_ist.dt.to_period('W-SUN').astype(str)
with st.sidebar:
    st.header('Filters')
    cities=st.multiselect('City',sorted(df.city_clean.unique()),default=sorted(df.city_clean.unique()))
    bands=st.multiselect('Hour band',sorted(df.hour_band.unique()),default=sorted(df.hour_band.unique()))
    weeks=st.multiselect('Week',sorted(df.week.unique()),default=sorted(df.week.unique()))
    groups=st.multiselect('Experiment group',sorted(df.experiment_group.dropna().unique()),default=sorted(df.experiment_group.dropna().unique()))
    st.caption('All metrics recalculate on filtered delivered orders.')
x=df[df.city_clean.isin(cities)&df.hour_band.isin(bands)&df.week.isin(weeks)&df.experiment_group.isin(groups)]
if x.empty: st.warning('No orders match the selected filters.'); st.stop()
night=x[x.night]; total=len(x)
k=st.columns(5)
k[0].metric('Delivered orders',f'{total:,}')
k[1].metric('GMV',f'₹{x.gmv.sum():,.0f}')
k[2].metric('AOV',f'₹{x.gmv.mean():,.2f}')
k[3].metric('Contribution / order',f'₹{x.contribution_margin.mean():,.2f}')
k[4].metric('On-time',f'{x.on_time.mean()*100:.1f}%')
st.divider()
a,b=st.columns(2)
with a:
    st.subheader('Hour-band performance')
    st.dataframe(x.groupby('hour_band').agg(orders=('order_id','count'),GMV=('gmv','sum'),AOV=('gmv','mean'),on_time_pct=('on_time',lambda s:s.mean()*100),CM_per_order=('contribution_margin','mean')).round(2),use_container_width=True)
with b:
    st.subheader('City × hour-band unit economics')
    st.dataframe(x.groupby(['city_clean','hour_band']).agg(orders=('order_id','count'),GMV=('gmv','sum'),CM_per_order=('contribution_margin','mean')).round(2),use_container_width=True)
st.subheader('Weekly trend')
weekly=x.groupby(['week','hour_band']).agg(orders=('order_id','count'),GMV=('gmv','sum'),AOV=('gmv','mean'),CM_per_order=('contribution_margin','mean')).reset_index()
st.line_chart(weekly.pivot(index='week',columns='hour_band',values='orders'))
st.dataframe(weekly.round(2),use_container_width=True)
st.subheader('Experiment group readout')
exp=x[x.night].groupby('experiment_group').agg(night_orders=('order_id','count'),assigned_customers_with_orders=('customer_id','nunique'),AOV=('gmv','mean'),CM_per_order=('contribution_margin','mean'),delivery_fee=('delivery_fee','mean')).round(2)
st.dataframe(exp,use_container_width=True)
st.subheader('Order-level drill-down')
st.dataframe(x[['order_id','customer_id','city_clean','ts_ist','hour_band','experiment_group','gmv','discount','delivery_fee','on_time','contribution_margin']].sort_values('ts_ist',ascending=False),use_container_width=True)
st.caption('Note: contribution margin includes fully-loaded night store cost allocated at city level across night orders, including all enabled store-nights in the launch window.')
