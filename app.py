import streamlit as st

from cab import DECISIONS, failure_counts, recommendation, risk_score, scenario


st.set_page_config(page_title="Change advisory board", layout="wide", page_icon=":material/fact_check:")
st.title("Change advisory board")
st.caption("Synthetic change review · IT service operations")

changes = scenario()
failures, completed = failure_counts(changes)
pending = [row for row in changes if row[5] == "Pending"]
high_risk = sum(recommendation(risk_score(row[3], row[8], row[4])) == "Defer" for row in pending)

queue_metric, risk_metric, rate_metric = st.columns(3)
queue_metric.metric("Pending review", len(pending), border=True)
risk_metric.metric("Recommended deferrals", high_risk, border=True)
rate_metric.metric("Change failure rate", f"{failures / completed:.0%}" if completed else "N/A", border=True)
st.caption(f"Failure rate covers {completed} completed implementations. Failed and rolled-back changes count in the numerator.")

st.subheader("Review queue")
st.dataframe(
    [
        {
            "Change": change_id, "Request": title, "Service": service,
            "Affected services": affected, "Score": risk_score(likelihood, critical, rollback),
            "Recommendation": recommendation(risk_score(likelihood, critical, rollback)),
        }
        for change_id, title, service, likelihood, rollback, _, _, affected, critical, _ in pending
    ],
    hide_index=True,
    width="stretch",
)

labels = {row[0]: f"{row[0]} · {row[1]}" for row in pending}
selected = st.selectbox("Inspect change", tuple(labels), format_func=labels.__getitem__)
row = next(change for change in pending if change[0] == selected)
_, _, _, likelihood, rollback, _, _, affected, critical, services = row
left, right = st.columns(2, border=True)
left.markdown("##### Dependency impact")
left.write(f"{affected} services affected, including {critical} critical")
left.caption(services)
right.markdown("##### Rollback scenario")
scenario_rollback = right.toggle("Rollback plan ready", value=rollback, key=selected)
score = risk_score(likelihood, critical, scenario_rollback)
right.write(f"{recommendation(score)} · risk score {score}")
right.caption(f"Likelihood {likelihood} + critical service impact {2 * min(critical, 3)} + rollback penalty {0 if scenario_rollback else 2}")

with st.expander("Decision history"):
    st.dataframe(
        [
            {"Change": change_id, "Decision": decision, "Rationale": rationale}
            for change_id, decision, rationale in DECISIONS
        ],
        hide_index=True,
        width="stretch",
    )
