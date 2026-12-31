import joblib
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Customer Insights", page_icon="🛍️", layout="wide")

@st.cache_resource
def load_data():
    return joblib.load("app_data.joblib")

data = load_data()
customers, rules = data["customers"], data["rules"]

st.title("Customer Insights and Recommendations")
st.caption(f"Online Retail II. Scores estimate who will purchase in the 90 days from {data['snapshot']:%d %B %Y}.")

tab1, tab2, tab3, tab4 = st.tabs(["Customer lookup", "Target list", "Segments", "Recommendations"])

with tab1:
    cid = st.selectbox("Customer ID", customers.index)
    c = customers.loc[cid]
    a, b = st.columns(2)
    a.metric("Purchase score (0 to 100)", f"{c.score * 100:.0f}")
    b.metric("Segment", c.segment)
    d, e, f = st.columns(3)
    d.metric("Days since last purchase", int(c.recency))
    e.metric("Orders", int(c.frequency))
    f.metric("Total spend (£)", f"{c.monetary:,.0f}")

with tab2:
    share = st.slider("Share of customers to contact (%)", 5, 100, 20, step=5)
    choice = st.radio("Segment", ["All"] + sorted(customers.segment.unique()), horizontal=True)
    pool = customers if choice == "All" else customers[customers.segment == choice]
    top = pool.sort_values("score", ascending=False).head(int(len(pool) * share / 100))
    st.write(f"**{len(top):,} customers selected**")
    st.dataframe(top)
    st.download_button("Download list (CSV)", top.to_csv(), "target_customers.csv", "text/csv")

with tab3:
    summary = customers.groupby("segment").agg(
        customers=("score", "size"), median_days_since_purchase=("recency", "median"),
        median_orders=("frequency", "median"), median_spend=("monetary", "median"),
        average_score=("score", "mean"))
    st.dataframe(summary.round(2))
    st.bar_chart(summary["customers"])

with tab4:
    products = sorted({p for items in rules.if_bought for p in items})
    product = st.selectbox("Product in the basket", products)
    match = rules[rules.if_bought.apply(lambda items: product in items and len(items) == 1)]
    found = {}
    for _, r in match.sort_values("confidence", ascending=False).iterrows():
        for item in r.suggest:
            found.setdefault(item, r.confidence)
    if found:
        st.write("**Frequently bought together:**")
        for item, confidence in list(found.items())[:5]:
            st.write(f"- {item} (in {confidence:.0%} of baskets with the selected product)")
    else:
        st.info("No single-product rule for this item.")
