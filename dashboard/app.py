from pathlib import Path
import json
import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data/aggregated"
AXES={"service","day","month","region","state","district","age_field"}
st.set_page_config(page_title="Aadhaar Activity Atlas",layout="wide")

@st.cache_data(max_entries=256)
def query(dims, selections=None, period=None):
    assert set(dims)<=AXES and set(selections or {})<=AXES
    params=[str(DATA/"*.parquet")]
    predicates=[]
    for k,values in (selections or {}).items():
        if values:
            predicates.append(f"{k} in (select unnest(?))")
            params.append(values)
    if period:
        predicates.append("day between ? and ?")
        params.extend(period)
    where=" where "+" and ".join(predicates) if predicates else ""
    axes="".join(x+", " for x in dims)
    with duckdb.connect(config={"threads":2}) as db:
        return db.execute(f"""select {axes}sum(activity)::bigint activity from
        (select *,regexp_extract(filename,'([^/]+)[.]parquet$',1) service,date_trunc('month',day)::date as month
        from read_parquet(?,filename=true)) {where} group by all order by all""",params).df()

services=["Enrolment","Demographic","Biometric"]
pages=["National overview",*services,"Regional intelligence","Comparisons","Analytical insights","Data quality"]
st.sidebar.title("Activity Atlas")
page=st.sidebar.radio("Workspace",pages)
if st.sidebar.button("Reset filters"):
    for k in list(st.session_state):
        if k.startswith("f_"): del st.session_state[k]
    st.rerun()
filters={"service":[page] if page in services else st.sidebar.multiselect("Dataset",services,key="f_service")}
days=query(("day",),filters).day
lo,hi=days.min().date(),days.max().date()
period=st.sidebar.date_input("Observation period",(lo,hi),key="f_date")
if len(period)!=2: st.info("Select both dates.");st.stop()
for axis,title in [("region","Region"),("state","State / UT"),("district","District"),("age_field","Source age field")]:
    options=query((axis,),filters,period)[axis].tolist()
    k="f_"+axis
    if k in st.session_state: st.session_state[k]=[v for v in st.session_state[k] if v in options]
    filters[axis]=st.sidebar.multiselect(title,options,key=k)
def table(*axes):return query(axes,filters,period)
def chart(fig):st.plotly_chart(fig,width="stretch",config={"displaylogo":False})
st.caption("AADHAAR ANALYTICS  /  REGIONAL INTELLIGENCE")
st.title(page)
st.caption("Independent analytical project developed using publicly available UIDAI datasets. Not an official UIDAI application.")
totals=table("service")
if totals.empty: st.info("No source observations match this selection.");st.stop()
for col,r in zip(st.columns(len(totals)),totals.itertuples()):col.metric(r.service+" activities",f"{r.activity:,}")
st.caption("Recorded activities can include multiple events for one person. Biometric coverage is partial.")
trend=table("month","service")
if page=="Data quality":
    st.subheader("Retained rows and recorded activities")
    st.dataframe(json.loads((DATA/"audit.json").read_text()))
    st.subheader("Archived raw-source audit")
    st.dataframe(json.loads((ROOT/"reports/summary.json").read_text()))
    st.write("The notebook removes exact repeats before geographic trimming. Regional membership follows its original dictionary. Unmatched labels remain Unknown.")
    st.dataframe(table("region","state"))
elif page=="Comparisons":
    axis=st.selectbox("Compare by",["region","state","age_field","service"])
    t=table(axis,"month")
    metric=st.radio("Measure",["Activities","Within-month share (%)"],horizontal=True)
    t[metric]=t.activity if metric=="Activities" else 100*t.activity/t.groupby("month").activity.transform("sum").replace(0,float("nan"))
    chart(px.line(t,x="month",y=metric,color=axis,markers=True))
    st.caption("Share denominator: all selected activity in the same month.")
    ref=st.date_input("Reference period",period,key="f_reference")
    if len(ref)==2:
        reference=query((axis,),filters,ref).rename(columns={"activity":"reference"})
        comp=table(axis).merge(reference,on=axis,how="outer")
        comp["difference"]=comp.activity-comp.reference
        comp["change (%)"]=100*comp.difference/comp.reference.replace(0,float("nan"))
        st.dataframe(comp,hide_index=True)
elif page=="Analytical insights":
    for s,g in trend.groupby("service"):
        peak=g.loc[g.activity.idxmax()]
        st.subheader(s)
        st.write(f"Highest observed monthly activity: {peak.activity:,} in {peak.month:%B %Y}.")
        vals=table("state","service").query("service == @s").nlargest(3,"activity")
        if g.activity.sum():st.write(f"{', '.join(vals.state)} account for {vals.activity.sum()/g.activity.sum():.1%} of the selected activity.")
        g=g.copy()
        g["monthly change"]=g.activity.diff().where(g.month.dt.to_period("M").astype(int).diff()==1)
        st.dataframe(g,hide_index=True)
    st.caption("Reporting days vary. One partial year cannot establish recurring seasonality.")
else:
    obs=table("day")
    st.caption(f"{len(obs)} observed dates · {obs.day.min():%d %b %Y} to {obs.day.max():%d %b %Y} · {len(table('state'))} source state/UT labels")
    grid=pd.MultiIndex.from_product([pd.date_range(trend.month.min(),trend.month.max(),freq="MS"),trend.service.unique()],names=["month","service"])
    chart(px.line(trend.set_index(["month","service"]).reindex(grid).reset_index(),x="month",y="activity",color="service",markers=True,title="Monthly recorded activity"))
    if page=="Regional intelligence":
        geo=json.loads((ROOT/"data/india.geojson").read_text())
        names={f["properties"]["shapeName"].casefold():f["properties"]["shapeName"] for f in geo["features"]}
        t=table("state")
        t["boundary"]=t.state.str.casefold().map(names)
        valid=t.dropna().groupby("boundary",as_index=False).activity.sum()
        if len(valid):chart(px.choropleth_map(valid,geojson=geo,locations="boundary",featureidkey="properties.shapeName",color="activity",map_style="white-bg",center={"lat":23,"lon":82},zoom=3))
        st.caption("DataMeet India community via geoBoundaries gbOpen, CC BY 2.5 IN. Unmatched labels appear below.")
        st.dataframe(t[t.boundary.isna()][["state","activity"]],hide_index=True)
    axis=st.radio("Heatmap geography",["region","state"],horizontal=True)
    for s,g in table(axis,"month","service").groupby("service"):
        matrix=g.pivot(index=axis,columns="month",values="activity")
        matrix.columns=matrix.columns.strftime("%Y-%m")
        chart(px.imshow(matrix,aspect="auto",color_continuous_scale="Viridis",title=f"{s} · {axis} by month"))
    chart(px.bar(table("service","age_field"),x="activity",y="age_field",color="service",orientation="h"))
    st.dataframe(table("state","district").sort_values("activity",ascending=False),hide_index=True)
dims=st.selectbox("Download breakdown",[("service","month"),("region","month","service"),("state","district","service"),("age_field","service")],format_func=lambda x:" / ".join(x))
st.download_button("Download aggregated CSV",table(*dims).to_csv(index=False),"filtered_activity.csv","text/csv")
