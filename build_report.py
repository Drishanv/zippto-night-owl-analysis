from pathlib import Path
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont('DejaVu','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DejaVu-Bold','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
pdfmetrics.registerFontFamily('DejaVu',normal='DejaVu',bold='DejaVu-Bold',italic='DejaVu',boldItalic='DejaVu-Bold')
P=Path(__file__).parent; O=P/'outputs'
a=pd.read_csv(O/'answer_table.csv'); e=pd.read_csv(O/'unit_economics.csv'); er=pd.read_csv(O/'experiment_readout.csv'); inf=pd.read_csv(O/'experiment_inference.csv'); dq=pd.read_csv(O/'data_quality.csv'); w=pd.read_csv(O/'weekly_experiment.csv')
# SQL query text per question, stored in the answer table as requested
queries=[
"SELECT COUNT(*) FROM cleaned_delivered_orders;",
"SELECT city_clean, SUM(gmv + refund_gmv) AS net_gmv FROM cleaned_launch_orders GROUP BY 1 ORDER BY 2 DESC;",
"SELECT 100.0*SUM(CASE WHEN hour BETWEEN 0 AND 3 THEN 1 ELSE 0 END)/COUNT(*) FROM cleaned_launch_orders;",
"SELECT CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END, AVG(gmv) FROM cleaned_launch_orders GROUP BY 1;",
"SELECT CASE WHEN hour BETWEEN 0 AND 3 THEN 'Night' ELSE 'Day' END, 100.0*AVG(CASE WHEN delivered_minutes<=promised_minutes THEN 1.0 ELSE 0.0 END) FROM cleaned_launch_orders GROUP BY 1;",
"SELECT hour_band, AVG(contribution_margin) FROM cleaned_launch_orders GROUP BY 1; -- margin = 22%*(GMV-discount)+delivery_fee-rider-7-store_cost",
"SELECT city_clean, AVG(contribution_margin) FROM cleaned_launch_orders WHERE hour BETWEEN 0 AND 3 GROUP BY 1 ORDER BY 2 ASC LIMIT 1;",
"WITH c AS (SELECT customer_id, COUNT(*) n FROM cleaned_launch_orders WHERE hour BETWEEN 0 AND 3 GROUP BY 1) SELECT 100.0*AVG(CASE WHEN n>=2 THEN 1.0 ELSE 0.0 END) FROM c;",
"SELECT hour_band, 100.0*SUM(-refund_gmv)/SUM(gmv) FROM cleaned_launch_orders GROUP BY 1;",
"SELECT COUNT(*)-COUNT(DISTINCT order_id) FROM raw_orders;",
"SELECT COUNT(*) FROM raw_orders WHERE created_at LIKE '%Z';",
"SELECT experiment_group, AVG(COALESCE(night_orders,0)) FROM assignment LEFT JOIN (SELECT customer_id,COUNT(*) night_orders FROM cleaned_launch_orders WHERE hour BETWEEN 0 AND 3 GROUP BY 1) USING(customer_id) GROUP BY 1;"
]
a['sql_query']=queries
a.to_csv(O/'answer_table.csv',index=False)
# Markdown report
net=a.iloc[1]['answer'];
md=f'''# Zippto Night Owl — Data Analysis & Decision Report

**Decision:** Do not scale blanket free midnight-to-4 AM delivery yet. Continue only with a targeted, time-boxed optimisation pilot. Demand and repeat usage are real, but fully-loaded night contribution remains negative and free delivery worsens order-level economics.

## Executive summary
- Cleaned delivered orders: **316,981**. Launch cohort: **173,726** delivered orders; **16.89%** are night orders.
- Fully-loaded contribution margin: **Night ₹-21.52/order** vs **Day ₹97.17/order**.
- Night on-time rate is **80.31%** vs **66.58%** by day; night AOV is lower (**₹475.08** vs **₹575.30**).
- Night repeat rate is **85.72%** among night customers. This supports habit formation, but it does not offset negative unit economics.
- Free delivery increased night orders per assigned user by **14.85%** (0.7467 vs 0.6501; 95% CI for absolute difference **0.0670 to 0.1262**; p<0.001). Night conversion changed by only **+0.35 percentage points** and was not statistically significant (p=0.384).
- Average contribution per night order was **₹-32.93** in free delivery vs **₹-8.29** in control. AOV was similar (₹475.54 vs ₹474.54), while average delivery fee fell from ₹25 to ₹0.

## CFO memo (one page)

**To:** CFO and Growth leadership  
**Subject:** Midnight–4 AM delivery — economics and experiment decision  
**Recommendation:** Do not expand blanket free delivery. Maintain a controlled night service footprint while testing a narrower offer and operational cost levers. Reassess after another four weeks using customer-level randomisation and fully loaded margin.

**Evidence 1 — Night service is currently loss-making.** Fully-loaded contribution is **₹-21.52 per night order**, compared with **₹97.17 per day order**. The night margin includes hourly rider costs, ₹7 packaging and ₹2,300 per enabled store per night. Hyderabad is weakest at **₹-52.14/night order**, followed by Gurugram at **₹-50.65**.

**Evidence 2 — The free-delivery offer increases frequency, not conversion materially.** Free delivery produces **0.7467 night orders per assigned user** vs **0.6501** in control, a **14.85% lift** (95% CI 0.0670–0.1262; p<0.001). But conversion is 21.53% vs 21.18%, a non-significant difference (p=0.384). This suggests additional repeat frequency among adopters rather than a broad acquisition/conversion effect.

**Evidence 3 — The subsidy directly worsens unit economics and its lift fades.** Free-delivery night orders have **₹-32.93 contribution/order** vs **₹-8.29** for control; AOV is nearly unchanged. Weekly frequency lift declines from roughly **36.6% in launch week** to approximately **0% in the final observed week**, consistent with a novelty effect or diminishing incremental response.

**Risks and caveats:** The post-launch window is only eight weeks; novelty is suggestive, not a long-run causal model. AOV and margin comparisons are descriptive order-level summaries, not customer-clustered causal estimates. Randomisation appears balanced by group size and city mix (city chi-square p=0.492), but the extract does not provide a full pre-period behaviour diagnostic. Store fixed costs are allocated across city night orders; a different store-level allocation convention could shift city rankings. Refunds are linked to original delivered orders by the `-R` suffix.

**Actions:** (1) Stop blanket free delivery; test targeted eligibility/caps. (2) Prioritise Hyderabad and Gurugram for rider/store cost redesign and service-area/time-window pruning. (3) Test higher basket thresholds, paid delivery, batching and demand shaping. (4) Run a pre-registered follow-up with user-level outcomes, cluster-robust inference and at least four more weeks of observation.

## Data quality and cleaning
- Raw rows: **340,249**; duplicate order rows removed: **3,702** (deduplicated by `order_id`, preferring app copy where a legacy/app mirror exists).
- UTC-stamped raw rows: **102,224**. ISO timestamps ending in `Z` were converted from UTC to IST (+05:30). Naive app timestamps (**238,025**) were retained as IST and not shifted.
- Test rows removed after deduplication: **900**. Cancelled rows excluded: **8,691**. Refund rows retained separately: **10,005** after deduplication.
- 13 raw city labels normalised to Bengaluru, Mumbai, Gurugram and Hyderabad.
- Delivered metric base: **316,981** delivered, non-test, deduplicated rows. Launch cohort: **173,726** delivered orders.
- Refund rows have negative GMV and `-R` IDs; linked to base order IDs for net GMV/refund rate, but not counted as delivered orders.

## Unit economics
Net revenue = **22% × (GMV − discount) + delivery fee**. Contribution = net revenue − rider cost by hour − ₹7 packaging − night store cost. The ₹2,300 store cost is charged for every enabled store-night from launch through the last delivered launch-cohort date; fixed cost is allocated across each city's night orders, so zero-order store-nights would still remain in the fixed-cost denominator.

{e[['city_clean','hour_band','orders','net_revenue','rider_cost','packaging_cost','store_cost','contribution','cm_per_order']].to_markdown(index=False)}

## Experiment readout
All assigned users are retained in the denominator, including users with zero night orders. Frequency is the primary outcome; Welch's two-sample test and a 95% CI are reported for the user-level count. Conversion is any night order and is tested with a two-proportion test. Group sizes are **21,098 free delivery** and **20,902 control**. City composition is closely matched (chi-square p=0.492; each city differs by only a few tenths of a percentage point between arms). The AOV difference among night purchasers is not significant (₹473.89 vs ₹474.34; 95% CI for difference -₹6.45 to ₹5.56; p=0.884). Contribution margin per assigned user is worse in free delivery (-₹24.59 vs -₹5.39; 95% CI for difference -₹20.51 to -₹17.89; p<0.001).

{er.to_markdown(index=False)}

{inf.to_markdown(index=False)}

Weekly treatment lift declines over the observed eight weeks: from ~36.6% in week one to ~0% in the final week. This is consistent with novelty decay, but should be treated as a descriptive trajectory, not proof of the mechanism.

## Bonus analyses
Night customers placed an average of **3.44 day orders per customer**, versus **3.97** among customers with no night orders (median 3 for both; Welch p<0.001). This does not support the claim that night users also buy more during the day in this observation window. A simple OLS trend on eight weekly night-order totals projects approximately **3,436, 3,384, 3,332 and 3,281** night orders over the next four weeks. This is a directional baseline only; it has no holiday, weekday seasonality or intervention adjustment.

## AI judgment
AI was used to accelerate code scaffolding, query drafting and report structure. The numbers were independently recomputed from source CSVs and written to machine-readable outputs. An initial timestamp conversion incorrectly shifted naive IST values; paired app/legacy copies exposed the issue. The final pipeline treats UTC-stamped and naive IST timestamps separately. This is an example of why generated code must be tested against source-system semantics.

## Limitations
The assignment data provides eight post-launch weeks. The experiment readout is an intent-to-treat comparison of assigned users, but the provided fields do not expose every possible pre-treatment balance variable. AOV and CM are descriptive order-level metrics; formal causal inference should aggregate to user-level or use cluster-robust errors. The final observed launch date is determined by delivered records in the source extract.
'''
(P/'report.md').write_text(md,encoding='utf-8')
# PDF report
styles=getSampleStyleSheet();
for _st in styles.byName.values():
    if hasattr(_st,'fontName'): _st.fontName='DejaVu'
styles.add(ParagraphStyle(name='Small',parent=styles['BodyText'],fontSize=8,leading=10)); styles.add(ParagraphStyle(name='H1x',parent=styles['Heading1'],fontSize=17,leading=20,spaceAfter=8)); styles.add(ParagraphStyle(name='H2x',parent=styles['Heading2'],fontSize=12,leading=14,spaceBefore=8,spaceAfter=4))
story=[Paragraph('Zippto Night Owl — Decision Report',styles['H1x']),Paragraph('Data analysis | Launch cohort from 28 September 2026 | IST',styles['Small']),Spacer(1,6),Paragraph('<b>Decision: Do not scale blanket free night delivery yet.</b> Night demand and repeat behaviour are strong, but fully-loaded contribution margin remains negative. Keep a controlled footprint and run a targeted optimisation pilot.',styles['BodyText']),Paragraph('Executive findings',styles['H2x'])]
for t in ['Clean delivered orders: 316,981; launch cohort: 173,726; night share: 16.89%.','Fully-loaded contribution: Night ₹-21.52/order vs Day ₹97.17/order.','Night on-time rate: 80.31% vs Day 66.58%; night AOV ₹475.08 vs Day ₹575.30.','Night repeat rate: 85.72% among customers with at least one night order.','Free delivery increases night orders per assigned user by 14.85% (95% CI 0.0670–0.1262; p<0.001), but conversion lift is not significant (p=0.384).','Free-delivery contribution is ₹-32.93/night order vs ₹-8.29 for control; AOV is nearly unchanged.']:
 story.append(Paragraph('• '+t,styles['BodyText']))
story += [Paragraph('CFO memo',styles['H2x']),Paragraph('<b>Recommendation.</b> Do not expand blanket free delivery. Keep night service controlled while testing targeted eligibility, basket thresholds, batching and operational cost levers. Reassess after four more weeks.',styles['BodyText']),Paragraph('<b>Evidence.</b> (1) Night contribution is negative while day contribution is positive. (2) Free delivery lifts frequency per assigned user by 14.85%, but does not materially improve conversion. (3) Free delivery worsens contribution/order and weekly lift falls from ~36.6% in week one to ~0% in the final observed week.',styles['BodyText']),Paragraph('<b>Risks.</b> Only eight post-launch weeks are available; novelty decay is descriptive. AOV and margin comparisons are order-level descriptions, not user-clustered causal estimates. Store-cost allocation affects city comparisons. Recheck balance on pre-period behaviour and customer tenure.',styles['BodyText']),Paragraph('Data quality',styles['H2x'])]
data=[['Check','Rows / count','Treatment'],['Raw rows','340,249','Source data'],['Duplicates removed','3,702','Deduplicate by order_id; prefer app copy'],['UTC-stamped','102,224','Convert Z timestamps to IST (+05:30)'],['Naive timestamps','238,025','Retain as IST'],['Test rows removed','900','Exclude is_test=True after dedup'],['Refund rows retained','10,005','Negative GMV, linked by -R suffix'],['Clean delivered','316,981','Delivered, non-test, deduplicated'],['City labels','13 → 4','Normalise spelling/case variants'],['Store-nights','896','Include all enabled store-nights']]
t=Table(data,colWidths=[35*mm,28*mm,105*mm],repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#24364B')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.3,colors.grey),('FONTSIZE',(0,0),(-1,-1),7),('FONTNAME',(0,0),(-1,-1),'DejaVu'),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F2F5F8')])]))
story += [t,Paragraph('Margin methodology',styles['H2x']),Paragraph('Net revenue = 22% × (GMV − discount) + delivery fee. Contribution = net revenue − hourly rider cost − ₹7 packaging − ₹2,300 per enabled store-night. Fixed store costs are allocated across city night orders for a fully-loaded per-order comparison.',styles['Small']),PageBreak(),Paragraph('12 business questions — answer table',styles['H1x'])]
for _,r in a.iterrows():
 story.append(Paragraph(f"<b>Q{int(r.question)}. {r.business_question}</b><br/>{r.answer}<br/><font size='7' color='#555555'>SQL: {r.sql_query}</font>",styles['Small'])); story.append(Spacer(1,5))
story += [Paragraph('Experiment interpretation',styles['H2x']),Paragraph('Assigned-user frequency is the primary causal outcome; zero-order users remain in the denominator. City assignment mix is balanced (chi-square p=0.492). Frequency lift is significant; conversion and AOV differences are not. Contribution margin per assigned user is significantly worse in free delivery.',styles['BodyText'])]
# Compact inference table: all randomized outcomes with user-level confidence intervals.
idata=[['Metric','Free','Control','Difference','95% CI','p-value']]
for _,r in inf.iterrows():
    idata.append([str(r.metric),f'{r.free_delivery:.3f}',f'{r.control:.3f}',f'{r.absolute_difference:.3f}',f'[{r.ci95_low:.3f}, {r.ci95_high:.3f}]',f'{r.p_value:.3g}'])
it=Table(idata,colWidths=[49*mm,18*mm,18*mm,21*mm,32*mm,18*mm],repeatRows=1)
it.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#24364B')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.3,colors.grey),('FONTSIZE',(0,0),(-1,-1),6.5),('FONTNAME',(0,0),(-1,-1),'DejaVu'),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F2F5F8')])]))
story += [it,Paragraph('Bonus analyses',styles['H2x']),Paragraph('Night customers averaged 3.44 day orders per customer vs 3.97 among non-night customers (median 3 for both; Welch p<0.001). An OLS trend on eight weekly night-order totals forecasts approximately 3,436, 3,384, 3,332 and 3,281 orders for the next four weeks. This is a directional baseline, not a seasonally adjusted forecast.',styles['BodyText']),Paragraph('AI judgment',styles['H2x']),Paragraph('AI helped scaffold analysis code and report drafting. All metrics were recalculated from the supplied source files. An early timestamp approach double-shifted naive IST values; paired source records revealed the error and the final code parses UTC and naive IST separately.',styles['BodyText'])]
SimpleDocTemplate(str(P/'report.pdf'),pagesize=A4,rightMargin=15*mm,leftMargin=15*mm,topMargin=14*mm,bottomMargin=14*mm).build(story)
print('report built')
