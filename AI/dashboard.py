"""
Analytics Dashboard for the Smart Business Collaboration Agent
Run:  python -m streamlit run dashboard.py
Needs: pip install streamlit plotly pandas
Keep it in the same folder as agentTrial.py and companies.csv
"""
import os

os.environ.setdefault("GROQ_API_KEY", "not-set")  # lets the file import even without a key

import pandas as pd
import plotly.express as px
import streamlit as st

from agentTrial import COMPANIES, score_pair, match  # reuse the SAME scoring as the agent

st.set_page_config(page_title="Collaboration Dashboard", page_icon="🤝", layout="wide")
df = pd.DataFrame(COMPANIES)
if "source" not in df.columns:
    df["source"] = "sample"

st.title("🤝 Business Collaboration Dashboard")
st.caption("Market analysis and partner matching across the company database")

# ---------- KPIs ----------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Companies", len(df))
k2.metric("Industries", df["industry"].nunique())
k3.metric("Cities", df["city"].nunique())
k4.metric("Data sources", df["source"].nunique())

tab1, tab2, tab3 = st.tabs(["📊 Market overview", "🔥 Collaboration opportunities", "🎯 Match explorer"])

# ---------- TAB 1: overview ----------
with tab1:
    c1, c2 = st.columns(2)
    ind = df["industry"].value_counts().reset_index()
    ind.columns = ["industry", "companies"]
    c1.plotly_chart(px.bar(ind, x="companies", y="industry", orientation="h",
                           title="Companies by industry").update_yaxes(autorange="reversed"),
                    width="stretch")
    city = df["city"].value_counts().reset_index()
    city.columns = ["city", "companies"]
    c2.plotly_chart(px.bar(city, x="city", y="companies", title="Companies by city"),
                    width="stretch")

    c3, c4 = st.columns(2)
    c3.plotly_chart(px.pie(df, names="size", hole=0.5, title="Company size mix"),
                    width="stretch")
    aud = df["target_audience"].str.split(";").explode().value_counts().reset_index()
    aud.columns = ["audience", "companies"]
    c4.plotly_chart(px.bar(aud, x="audience", y="companies", title="Most targeted audiences"),
                    width="stretch")

    needs = df["looking_for"].str.split(";").explode().value_counts().head(10).reset_index()
    needs.columns = ["need", "companies"]
    st.plotly_chart(px.bar(needs, x="need", y="companies",
                           title="What companies are looking for (top 10 needs) - market demand"),
                    width="stretch")


# ---------- TAB 2: industry-to-industry opportunity heatmap ----------
@st.cache_data
def industry_matrix(sample=12):
    inds = sorted(df["industry"].unique())
    mat = pd.DataFrame(0.0, index=inds, columns=inds)
    for a in inds:
        A = df[df.industry == a].head(sample).to_dict("records")
        for b in inds:
            B = df[df.industry == b].head(sample).to_dict("records")
            vals = [score_pair(x, y)[0] for x in A for y in B if x["id"] != y["id"]]
            mat.loc[a, b] = round(sum(vals) / len(vals), 1) if vals else 0
    return mat


with tab2:
    st.subheader("Which industries collaborate best?")
    st.caption("Average match score between industries (higher = stronger collaboration potential)")
    mat = industry_matrix()
    st.plotly_chart(px.imshow(mat, text_auto=True, color_continuous_scale="Blues", aspect="auto"),
                    width="stretch")
    pairs = (mat.stack().reset_index())
    pairs.columns = ["industry_a", "industry_b", "avg_score"]
    pairs = pairs[pairs.industry_a < pairs.industry_b].sort_values("avg_score", ascending=False).head(8)
    st.markdown("**Top 8 industry pairs**")
    st.dataframe(pairs, width="stretch", hide_index=True)

# ---------- TAB 3: pick a company, see its matches ----------
with tab3:
    name = st.selectbox("Choose a company", df["name"].tolist())
    me = df[df.name == name].iloc[0].to_dict()
    st.write(f"**{me['name']}** - {me['description']}  |  looking for: `{me['looking_for']}`")

    rows = []
    for c in COMPANIES:
        if c["id"] == me["id"]:
            continue
        total, bd = score_pair(me, c)
        rows.append({"name": c["name"], "industry": c["industry"], "city": c["city"],
                     "score": total, **bd})
    res = pd.DataFrame(rows).sort_values("score", ascending=False)
    top = res.head(10)

    a, b = st.columns(2)
    parts = ["industry_fit", "audience_overlap", "same_city", "mutual_needs", "similar_size"]
    long = top.melt(id_vars="name", value_vars=parts, var_name="criterion", value_name="points")
    a.plotly_chart(px.bar(long, x="points", y="name", color="criterion", orientation="h",
                          title="Top 10 matches - why they score high").update_yaxes(autorange="reversed"),
                   width="stretch")
    b.plotly_chart(px.histogram(res, x="score", nbins=20, title="Score distribution across all companies"),
                   width="stretch")
    st.dataframe(top[["name", "industry", "city", "score"] + parts], width="stretch", hide_index=True)

    st.divider()
    if st.button("🤖 Ask the AI agent for explanations and outreach messages"):
        with st.spinner("Agent is planning, searching and scoring..."):
            out = match({k: me[k] for k in ["name", "industry", "description", "target_audience",
                                            "city", "size", "offers", "looking_for"]})
        st.write("Status:", out["status"])
        result = out.get("result") or {}
        if result.get("plan_summary"):
            st.info(result["plan_summary"])
        for r in result.get("recommendations", []):
            with st.expander(f"#{r.get('rank', '')}  {r.get('name', '')}  -  score {r.get('score', '')}"):
                if r.get("reason"):
                    st.write(r["reason"])
                for idea in r.get("collaboration_ideas", []):
                    st.write("- " + idea)
                if r.get("first_message"):
                    st.code(r["first_message"], language=None)