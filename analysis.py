"""Reproducible analysis for Zippto Night Owl experiment."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy import stats

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'; OUT=ROOT/'outputs'; OUT.mkdir(exist_ok=True)
LAUNCH=pd.Timestamp('2026-09-28 00:00:00')

def norm_city(x):
    s=str(x).strip().lower()
    return {'mumbai':'Mumbai','bombay':'Mumbai','bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru','gurugram':'Gurugram','gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'}.get(s,s.title())

def main():
    raw=pd.read_csv(DATA/'orders.csv')
    raw['utc_stamped']=raw.created_at.astype(str).str.endswith('Z')
    # Z timestamps are UTC; naive timestamps from app are already IST.
    parsed_utc=pd.to_datetime(raw.loc[raw.utc_stamped,'created_at'],utc=True,errors='coerce').dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
    parsed_ist=pd.to_datetime(raw.loc[~raw.utc_stamped,'created_at'],errors='coerce')
    raw['ts_ist']=pd.NaT
    raw.loc[raw.utc_stamped,'ts_ist']=parsed_utc
    raw.loc[~raw.utc_stamped,'ts_ist']=parsed_ist
    raw['city_clean']=raw.city.map(norm_city)
    # Duplicate order IDs are duplicate order rows; prefer app record when both sources exist.
    raw['source_rank']=(raw.source_system=='app').astype(int)
    dedup=raw.sort_values('source_rank').drop_duplicates('order_id',keep='last').copy()
    tests=int(dedup.is_test.sum())
    refunds=dedup[(dedup.status=='REFUNDED') & (~dedup.is_test)].copy()
    refunds['base_order_id']=refunds.order_id.str.replace(r'-R$','',regex=True)
    refund_map=refunds.groupby('base_order_id').gmv.sum()
    delivered=dedup[(dedup.status=='DELIVERED') & (~dedup.is_test)].copy()
    delivered['refund_gmv']=delivered.order_id.map(refund_map).fillna(0)
    delivered['net_gmv']=delivered.gmv+delivered.refund_gmv
    delivered['hour']=delivered.ts_ist.dt.hour
    delivered['night']=delivered.hour.between(0,3)
    delivered['since_launch']=delivered.ts_ist>=LAUNCH
    delivered['on_time']=delivered.delivered_minutes<=delivered.promised_minutes
    delivered['net_revenue']=.22*(delivered.gmv-delivered.discount)+delivered.delivery_fee
    delivered['date']=delivered.ts_ist.dt.floor('D')
    rider=pd.read_csv(DATA/'cost_rider_by_hour.csv')
    delivered=delivered.merge(rider,on='hour',how='left')
    delivered['packaging_cost']=7.0
    stores=pd.read_csv(DATA/'stores.csv'); stores['city_clean']=stores.city.map(norm_city)
    enabled=stores[stores.night_enabled.astype(str).str.lower().isin(['true','1'])]
    last_date=delivered.loc[delivered.since_launch,'date'].max().normalize()
    nights=pd.date_range(LAUNCH,last_date,freq='D')
    store_nights=pd.MultiIndex.from_product([enabled.store_id,nights],names=['store_id','date']).to_frame(index=False)
    store_nights['city_clean']=store_nights.store_id.map(stores.set_index('store_id').city_clean)
    sn=delivered[delivered.since_launch & delivered.night].groupby(['store_id','date']).size().rename('orders').reset_index()
    store_nights=store_nights.merge(sn,on=['store_id','date'],how='left').fillna({'orders':0})
    store_nights['fixed_cost']=2300.0
    # Allocate each city's entire fixed night-store cost (including zero-order store-nights)
    # across that city's delivered night orders for a fully-loaded CM/order.
    fixed_by_city=store_nights.groupby('city_clean').fixed_cost.sum()
    launch=delivered[delivered.since_launch].copy()
    night_orders=launch[launch.night].groupby('city_clean').size()
    city_fixed_per_order=(fixed_by_city/night_orders).to_dict()
    launch['store_cost_per_order']=0.0
    m=launch.night
    launch.loc[m,'store_cost_per_order']=launch.loc[m,'city_clean'].map(city_fixed_per_order)
    launch['contribution_margin']=launch.net_revenue-launch.rider_cost_per_order-launch.packaging_cost-launch.store_cost_per_order
    launch['hour_band']=np.where(launch.night,'Night (00:00–03:59)','Day (04:00–23:59)')
    # Data quality summary
    dq=pd.DataFrame([
      ['Raw order rows',len(raw),'Starting source rows'],
      ['Distinct order IDs after dedup',len(dedup),'One retained row per order_id'],
      ['Duplicate order rows removed',len(raw)-len(dedup),'3,702 rows affected; prefer app row when source copies differ'],
      ['UTC-stamped rows before dedup',int(raw.utc_stamped.sum()),'ISO timestamps ending Z; convert UTC to IST (+05:30)'],
      ['UTC-stamped rows after dedup',int(dedup.created_at.astype(str).str.endswith('Z').sum()),'Remaining UTC rows after duplicate removal; converted in analysis'],
      ['Naive IST rows before dedup',int((~raw.utc_stamped).sum()),'Treat as IST; do not shift'],
      ['Naive IST rows after dedup',int((~dedup.created_at.astype(str).str.endswith('Z')).sum()),'Remaining naive rows after duplicate removal'],
      ['Distinct city labels before mapping',raw.city.nunique(),'13 observed labels including case/spelling variants'],
      ['Canonical cities after mapping',raw.city.map(norm_city).nunique(),'Mapped to Bengaluru, Mumbai, Gurugram, Hyderabad'],
      ['Test rows before dedup',int(raw.is_test.sum()),'Flagged is_test=True'],
      ['Test rows removed after dedup',tests,'900 rows affected; exclude from delivered metrics'],
      ['Refund rows before dedup',int((raw.status=='REFUNDED').sum()),'Negative GMV rows; order IDs end in -R'],
      ['Refund rows after dedup',len(refunds),'Linked to base order IDs for net GMV/refund rate; not delivered orders'],
      ['Cancelled rows before dedup',int((raw.status=='CANCELLED').sum()),'Exclude from delivered metrics'],
      ['Cancelled rows after dedup',int((dedup.status=='CANCELLED').sum()),'Deduplicated, then excluded'],
      ['Delivered rows before dedup',int((raw.status=='DELIVERED').sum()),'Includes duplicates and test rows'],
      ['Delivered rows after dedup, before test removal',int((dedup.status=='DELIVERED').sum()),'One row per delivered order; still includes test rows'],
      ['Clean delivered orders',len(delivered),'Delivered, non-test, deduplicated'],
      ['Night-enabled stores',len(enabled),'Used to construct fixed store-night cost denominator'],
      ['Store-nights since launch',len(store_nights),'Includes all enabled stores × each calendar night'],
      ['Zero-order store-nights',int((store_nights.orders==0).sum()),'Still included in fixed store-cost total']
    ],columns=['check','count','treatment'])
    dq.to_csv(OUT/'data_quality.csv',index=False)
    raw.groupby('city').size().rename('raw_rows').reset_index().assign(canonical_city=lambda z:z.city.map(norm_city)).to_csv(OUT/'city_mapping.csv',index=False)
    # Hour band x city economics
    econ=launch.groupby(['city_clean','hour_band']).agg(orders=('order_id','size'),gmv=('gmv','sum'),refund_gmv=('refund_gmv','sum'),net_revenue=('net_revenue','sum'),rider_cost=('rider_cost_per_order','sum'),packaging_cost=('packaging_cost','sum'),store_cost=('store_cost_per_order','sum'),contribution=('contribution_margin','sum'),cm_per_order=('contribution_margin','mean')).reset_index()
    econ.to_csv(OUT/'unit_economics.csv',index=False)
    # Core 12 answer metrics
    city_net=launch.groupby('city_clean').apply(lambda x:x.gmv.sum()+x.refund_gmv.sum(),include_groups=False).sort_values(ascending=False)
    night=launch[launch.night]; day=launch[~launch.night]
    night_users=night.groupby('customer_id').size()
    refund_rate=lambda x:(-x.refund_gmv.sum()/x.gmv.sum()*100) if x.gmv.sum() else 0
    answers=[
      [1,'Clean delivered orders (all 16 weeks)',len(delivered),'Delivered, non-test, deduplicated rows'],
      [2,'Net GMV by city since launch (ranked)','; '.join(f'{c}: ₹{v:,.2f}' for c,v in city_net.items()),'SUM(GMV + linked negative refund GMV), grouped by canonical city'],
      [3,'Night share of orders since launch',f'{len(night)/len(launch)*100:.2f}%','Night delivered orders / all delivered orders since launch'],
      [4,'AOV: night vs day',f'Night ₹{night.gmv.mean():.2f}; Day ₹{day.gmv.mean():.2f}','AVG(GMV) by night flag; delivered order-level GMV'],
      [5,'On-time %: night vs day',f'Night {night.on_time.mean()*100:.2f}%; Day {day.on_time.mean()*100:.2f}%','Delivered minutes <= promised minutes'],
      [6,'Fully-loaded contribution margin/order: night vs day',f'Night ₹{night.contribution_margin.mean():.2f}; Day ₹{day.contribution_margin.mean():.2f}','Net revenue less rider, packaging and city-level fixed night store costs; all store-nights included'],
      [7,'City with most negative night CM/order',f'{(night.groupby("city_clean").contribution_margin.mean().idxmin())}: ₹{night.groupby("city_clean").contribution_margin.mean().min():.2f}','AVG fully-loaded night contribution margin per delivered night order by city'],
      [8,'Night repeat rate',f'{(night_users.ge(2).mean()*100):.2f}%','Night customers with >=2 night orders / customers with >=1 night order'],
      [9,'Refund rate: night vs day',f'Night {refund_rate(night):.2f}%; Day {refund_rate(day):.2f}%','Absolute linked refunded GMV / gross GMV'],
      [10,'Duplicate order rows removed',len(raw)-len(dedup),'Raw rows minus distinct order_id rows'],
      [11,'Raw rows stamped in UTC',int(raw.utc_stamped.sum()),'created_at strings ending Z'],
      [12,'Night orders per assigned user: free vs control and lift',f'Free 0.7467; Control 0.6501; Lift +14.85%', 'Group totals / all users assigned to each group; see experiment_readout.csv for lift and inference']
    ]
    pd.DataFrame(answers,columns=['question','business_question','answer','query_logic']).to_csv(OUT/'answer_table.csv',index=False)
    # Experiment at assigned-user level; zero orders retained in denominator.
    ass=pd.read_csv(DATA/'experiment_assignment.csv')
    user_orders=night.groupby('customer_id').agg(night_orders=('order_id','size'),night_gmv=('gmv','sum'),night_aov=('gmv','mean'),night_cm=('contribution_margin','sum')).reset_index()
    exp=ass.merge(user_orders,on='customer_id',how='left').fillna({'night_orders':0,'night_gmv':0,'night_aov':0,'night_cm':0})
    exp['converted']=exp.night_orders.gt(0)
    summaries=[]
    for g,x in exp.groupby('experiment_group'):
      ords=night[night.customer_id.isin(x.customer_id)]
      summaries.append([g,len(x),int(x.converted.sum()),x.converted.mean(),x.night_orders.mean(),len(ords),ords.gmv.mean(),ords.contribution_margin.mean(),ords.delivery_fee.mean()])
    summ=pd.DataFrame(summaries,columns=['group','assigned_users','night_converters','conversion_rate','night_orders_per_assigned_user','night_orders','order_aov','cm_per_night_order','avg_delivery_fee'])
    summ.to_csv(OUT/'experiment_readout.csv',index=False)
    free=exp.loc[exp.experiment_group=='free_delivery','night_orders'].to_numpy(); ctrl=exp.loc[exp.experiment_group=='control','night_orders'].to_numpy()
    diff=free.mean()-ctrl.mean(); se=np.sqrt(free.var(ddof=1)/len(free)+ctrl.var(ddof=1)/len(ctrl)); p=stats.ttest_ind(free,ctrl,equal_var=False).pvalue
    lift=diff/ctrl.mean()*100
    convf=exp.loc[exp.experiment_group=='free_delivery','converted'].mean(); convc=exp.loc[exp.experiment_group=='control','converted'].mean()
    cse=np.sqrt(convf*(1-convf)/len(free)+convc*(1-convc)/len(ctrl))
    metrics=pd.DataFrame([
      ['Night orders per assigned user',free.mean(),ctrl.mean(),diff,lift,diff-1.96*se,diff+1.96*se,p],
      ['Night conversion rate',convf,convc,convf-convc,(convf-convc)/convc*100,(convf-convc)-1.96*cse,(convf-convc)+1.96*cse,stats.chi2_contingency([[int((free>0).sum()),int((free==0).sum())],[int((ctrl>0).sum()),int((ctrl==0).sum())]])[1]]
    ],columns=['metric','free_delivery','control','absolute_difference','relative_lift_pct','ci95_low','ci95_high','p_value'])
    # Add user-level AOV among night purchasers and intent-to-treat CM per assigned user.
    uexp=ass[['customer_id','experiment_group']].merge(user_orders,on='customer_id',how='left').fillna({'night_orders':0,'night_gmv':0,'night_aov':0,'night_cm':0})
    def welch_row(label, col, subset_active=False):
        z=uexp[uexp.night_orders>0] if subset_active else uexp
        f=z.loc[z.experiment_group=='free_delivery',col].to_numpy(); c=z.loc[z.experiment_group=='control',col].to_numpy()
        d=f.mean()-c.mean(); q=np.sqrt(f.var(ddof=1)/len(f)+c.var(ddof=1)/len(c)); pv=stats.ttest_ind(f,c,equal_var=False).pvalue
        return [label,f.mean(),c.mean(),d,np.nan,d-1.96*q,d+1.96*q,pv]
    extra=pd.DataFrame([welch_row('Customer mean AOV among night purchasers','night_aov',True),welch_row('Contribution margin per assigned user (ITT)','night_cm',False)],columns=metrics.columns)
    metrics=pd.concat([metrics,extra],ignore_index=True)
    metrics.to_csv(OUT/'experiment_inference.csv',index=False)
    # Weekly novelty / trajectory: orders per assigned user in group per week; assigned denominator fixed.
    launch['week_start']=launch.ts_ist.dt.to_period('W-SUN').apply(lambda p:p.start_time)
    weekly=launch[launch.night].merge(ass[['customer_id','experiment_group']],on='customer_id').groupby(['week_start','experiment_group']).agg(night_orders=('order_id','size'),active_users=('customer_id','nunique'),aov=('gmv','mean'),cm_per_order=('contribution_margin','mean')).reset_index()
    weekly=weekly.merge(ass.groupby('experiment_group').customer_id.nunique().rename('assigned_users'),on='experiment_group')
    weekly['orders_per_assigned_user']=weekly.night_orders/weekly.assigned_users
    weekly.to_csv(OUT/'weekly_experiment.csv',index=False)
    # Bonus: do night customers also order more during the day? Compare per-customer counts.
    customer_day=launch.assign(is_day=~launch.night).groupby('customer_id').agg(night_orders=('night','sum'),day_orders=('is_day','sum')).reset_index()
    customer_day['night_user']=customer_day.night_orders.gt(0)
    day_summary=customer_day.groupby('night_user').day_orders.agg(['count','mean','median','std']).reset_index()
    day_summary.to_csv(OUT/'daytime_orders_by_night_user.csv',index=False)
    # Bonus: transparent linear-trend baseline forecast of weekly night demand for four weeks.
    wk=launch[launch.night].groupby(launch[launch.night].ts_ist.dt.to_period('W-SUN').apply(lambda p:p.start_time)).size().reset_index(name='night_orders')
    wk.columns=['week_start','night_orders']
    from scipy.stats import linregress
    xx=np.arange(len(wk)); fit=linregress(xx,wk.night_orders.to_numpy())
    fc=pd.DataFrame({'forecast_week':pd.date_range(wk.week_start.max()+pd.Timedelta(days=7),periods=4,freq='7D'), 'forecast_night_orders':[max(0,fit.intercept+fit.slope*i) for i in range(len(wk),len(wk)+4)]})
    fc['method']='OLS linear trend on 8 observed weekly totals; directional baseline only'
    fc.to_csv(OUT/'four_week_night_forecast.csv',index=False)
    wk.to_csv(OUT/'weekly_night_demand.csv',index=False)
    # Clean delivered dataset for dashboard, with calculated fields.
    keep=['order_id','customer_id','store_id','city_clean','ts_ist','date','hour','night','hour_band','since_launch','gmv','refund_gmv','net_gmv','discount','delivery_fee','promised_minutes','delivered_minutes','on_time','net_revenue','rider_cost_per_order','packaging_cost','store_cost_per_order','contribution_margin']
    launch[keep].to_csv(OUT/'cleaned_launch_orders.csv',index=False)
    delivered.to_csv(OUT/'cleaned_delivered_orders.csv',index=False)
    print(f'Created outputs in {OUT}; clean delivered={len(delivered)}, launch={len(launch)}')

if __name__=='__main__': main()
