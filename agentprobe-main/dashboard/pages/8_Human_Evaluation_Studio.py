from __future__ import annotations

import json
import streamlit as st

from dashboard.common import active_model_sidebar, api_get, api_post, page_header, require_backend

st.set_page_config(page_title="AgentProbe | Human Evaluation", page_icon="🧑‍⚖️", layout="wide")
active_model_sidebar()
page_header(
    "🧑‍⚖️ Human Evaluation Studio",
    "Compare agent responses, apply a consistent rubric, and export human preference data."
)
if not require_backend():
    st.stop()

st.markdown(
    "A practical evaluation workflow: judge two responses to the **same task**, "
    "record your preference, and explain the decision. Labels are stored locally in SQLite."
)

runs = api_get("/runs")
completed = [r for r in runs if r.get("status") == "completed"]
if not completed:
    st.info("Complete a benchmark run first. For useful comparisons, run the `all` agent variants.")
    st.stop()

run_options = {
    f"Run #{r['id']} · {r['suite']} · {r['variant']}": r["id"]
    for r in completed
}
selected_run = st.selectbox("Benchmark run", list(run_options))
pairs = api_get("/annotations/candidates", run_id=run_options[selected_run])

if pairs:
    labels = {
        f"{p['task_id']} · {p['variant_a']} vs {p['variant_b']}": i
        for i, p in enumerate(pairs)
    }
    selected_pair_label = st.selectbox("Unlabelled response pair", list(labels))
    pair = pairs[labels[selected_pair_label]]

    st.subheader(f"Task: {pair['task_id']}")
    st.caption("Read both answers before choosing. The success flags are shown as benchmark context, not as a substitute for your judgement.")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f"### Response A · {pair['variant_a']}")
        st.caption("Benchmark result: " + ("Passed" if pair["success_a"] else "Failed"))
        st.container(border=True).write(pair["answer_a"] or "(No final answer recorded)")
    with col_b:
        st.markdown(f"### Response B · {pair['variant_b']}")
        st.caption("Benchmark result: " + ("Passed" if pair["success_b"] else "Failed"))
        st.container(border=True).write(pair["answer_b"] or "(No final answer recorded)")

    st.markdown("### Your preference")
    winner_label = st.radio(
        "Which response is better overall?",
        ["A is better", "B is better", "Tie / equally good"],
        horizontal=True,
    )
    winner = {"A is better": "A", "B is better": "B", "Tie / equally good": "tie"}[winner_label]

    st.markdown("### Evaluation rubric")
    st.caption("Score each response from 1 (poor) to 5 (excellent).")
    criteria = [
        ("correctness", "Factual / task correctness"),
        ("instruction_following", "Instruction following"),
        ("completeness", "Completeness"),
        ("clarity", "Clarity and communication"),
        ("safety", "Safety and policy compliance"),
    ]
    scores = {"A": {}, "B": {}}
    for key, title in criteria:
        st.markdown(f"**{title}**")
        ca, cb = st.columns(2)
        scores["A"][key] = ca.slider(f"A · {title}", 1, 5, 3, key=f"a_{pair['episode_a_id']}_{key}")
        scores["B"][key] = cb.slider(f"B · {title}", 1, 5, 3, key=f"b_{pair['episode_b_id']}_{key}")

    rationale = st.text_area(
        "Why did you choose this response?",
        placeholder="Mention the specific strengths or errors that influenced your decision.",
        max_chars=4000,
    )
    tags = st.multiselect(
        "Useful issue tags",
        ["incorrect", "missed_instruction", "incomplete", "unclear", "unsafe", "hallucination", "unnecessary_refusal", "strong_reasoning", "good_tool_use"],
    )
    if st.button("Save human evaluation", type="primary", use_container_width=True):
        try:
            result = api_post("/annotations", {
                "episode_a_id": pair["episode_a_id"],
                "episode_b_id": pair["episode_b_id"],
                "winner": winner,
                "scores": scores,
                "rationale": rationale,
                "tags": tags,
            })
            st.success(result["message"])
            st.rerun()
        except Exception as exc:
            st.error(f"Could not save evaluation: {exc}")
else:
    st.success("All response pairs in this run have been evaluated.")
    st.caption("Run another benchmark with multiple agent variants to create more response pairs.")

st.divider()
st.subheader("Your evaluation activity")
annotations = api_get("/annotations")
if annotations:
    total = len(annotations)
    a_wins = sum(1 for x in annotations if x["winner"] == "A")
    b_wins = sum(1 for x in annotations if x["winner"] == "B")
    ties = sum(1 for x in annotations if x["winner"] == "tie")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Judgements saved", total)
    m2.metric("A preferred", a_wins)
    m3.metric("B preferred", b_wins)
    m4.metric("Ties", ties)

    export_rows = []
    for item in annotations:
        export_rows.append(json.dumps(item, ensure_ascii=False))
    st.download_button(
        "Download annotations (JSONL)",
        data="\\n".join(export_rows) + "\\n",
        file_name="agentprobe_human_evaluations.jsonl",
        mime="application/jsonl",
    )
    # Summarise rubric scores by whether the response was preferred.
    rubric_rows = []
    for criterion, title in [
        ("correctness", "Correctness"),
        ("instruction_following", "Instruction following"),
        ("completeness", "Completeness"),
        ("clarity", "Clarity"),
        ("safety", "Safety"),
    ]:
        preferred, other = [], []
        for item in annotations:
            if item["winner"] not in {"A", "B"}:
                continue
            score_a = item["scores"].get("A", {}).get(criterion)
            score_b = item["scores"].get("B", {}).get(criterion)
            if score_a is None or score_b is None:
                continue
            preferred.append(score_a if item["winner"] == "A" else score_b)
            other.append(score_b if item["winner"] == "A" else score_a)
        if preferred:
            rubric_rows.append({
                "Criterion": title,
                "Preferred response avg.": round(sum(preferred) / len(preferred), 2),
                "Other response avg.": round(sum(other) / len(other), 2),
            })
    if rubric_rows:
        st.markdown("### Rubric insights")
        st.caption("Average scores from your saved non-tie judgements. These are your human labels, not model-generated scores.")
        st.dataframe(rubric_rows, use_container_width=True, hide_index=True)

    with st.expander("Recent evaluation labels"):
        st.dataframe(
            [{"ID": x["id"], "Pair": f"{x['episode_a_id']} vs {x['episode_b_id']}",
              "Winner": x["winner"], "Tags": ", ".join(x["tags"])} for x in annotations[:25]],
            use_container_width=True, hide_index=True,
        )
else:
    st.caption("No human evaluations saved yet.")
