"""AI Workforce Priority Dashboard. Run with: streamlit run app.py"""

from pathlib import Path
from typing import Any
from html import escape
from textwrap import fill

import pandas as pd
import altair as alt
import streamlit as st

import backend_analysis as backend


ROOT = Path(__file__).resolve().parent
OCCUPATION_PATH = ROOT / "data" / "processed" / "occupation_dashboard.csv"
TASK_PATH = ROOT / "data" / "processed" / "occupation_tasks.csv"

st.set_page_config(page_title="AI Workforce Priority Dashboard", page_icon="\U0001F916", layout="wide", initial_sidebar_state="expanded")
st.markdown(
    """
    <style>
      .stApp { background: #f5f8f8; color: #172b3a; }
      [data-testid="stSidebar"] { background: #edf3f2; }
      .block-container { padding-top: 1.7rem; max-width: 1500px; }
      .eyebrow { color: #2b7a78; font-weight: 700; letter-spacing: .11em; text-transform: uppercase; font-size: .75rem; }
      .lede { color: #627585; font-size: 1rem; margin-top: -.35rem; }
      [data-testid="stMetric"] { background: white; padding: 1rem; border: 1px solid #dce5e9; border-radius: 12px; min-width: 0; min-height: 118px; }
      [data-testid="stMetricLabel"] { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; overflow-wrap: anywhere; }
      [data-testid="stMetricValue"] { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; overflow-wrap: anywhere; word-break: break-word; line-height: 1.15; }
      .occupation-chart { max-height: 680px; overflow-y: auto; overflow-x: hidden; padding: .65rem .8rem; border: 1px solid #dce5e9; border-radius: 10px; background: #fff; }
      .occupation-chart.mode-chart { max-height: none; overflow: visible; }
      .occupation-chart-scale, .occupation-chart-row { display: grid; grid-template-columns: minmax(220px, 42%) minmax(0, 1fr); column-gap: 1rem; align-items: center; }
      .occupation-chart-scale { position: sticky; top: 0; z-index: 1; padding: .25rem 0 .5rem; background: #fff; color: #627585; font-size: .75rem; }
      .occupation-chart-scale-title { margin-bottom: .2rem; text-align: center; }
      .occupation-chart-ticks { display: flex; justify-content: space-between; }
      .occupation-chart-row { min-height: 38px; padding: .3rem 0; border-top: 1px solid #edf1f3; }
      .occupation-chart-label { min-width: 0; color: #52617a; font-size: .82rem; line-height: 1.25; overflow-wrap: anywhere; }
      .occupation-chart-exposure { color: #718096; font-size: .72rem; margin-top: .15rem; }
      .occupation-chart-track { min-width: 0; height: 18px; display: flex; overflow: hidden; border-radius: 3px; background: #eef2f5; }
      .occupation-chart-bar { height: 100%; min-width: 0; }
      .occupation-chart-score { display: flex; align-items: center; gap: .5rem; }
      .occupation-chart-score .occupation-chart-track { flex: 1; }
      .occupation-chart-value { color: #52617a; font-size: .75rem; font-variant-numeric: tabular-nums; }
      .occupation-chart-legend { display: flex; flex-wrap: wrap; gap: .5rem 1rem; padding: .5rem 0; color: #627585; font-size: .75rem; }
      .occupation-chart-legend span { display: inline-flex; align-items: center; gap: .35rem; }
      .occupation-chart-swatch { width: .65rem; height: .65rem; border-radius: 2px; }
      @media (max-width: 640px) { .occupation-chart-scale, .occupation-chart-row { grid-template-columns: minmax(130px, 40%) minmax(0, 1fr); column-gap: .6rem; } }
      div[data-testid="stDataFrame"] { border: 1px solid #dce5e9; border-radius: 10px; overflow: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Loading and validating dashboard data...")
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    occupations = backend.load_occupation_data(OCCUPATION_PATH)
    tasks = backend.load_task_data(TASK_PATH)
    validation = backend.validate_spec_alignment(occupations, tasks)
    return occupations, tasks, validation


def fmt(value: Any, digits: int = 0) -> str:
    if value is None or pd.isna(value):
        return "Unavailable"
    return f"{value:,.{digits}f}"


def pct(value: Any) -> str:
    return "Unavailable" if value is None or pd.isna(value) else f"{value:.1%}"


def occupation_label(row: pd.Series) -> str:
    return f"{row['occupation_title']} | {row['soc_code']}"


def render_table(
    frame: pd.DataFrame,
    key: str,
    *,
    number_formats: dict[str, str] | None = None,
    wrap_columns: tuple[str, ...] = (),
    download_frame: pd.DataFrame | None = None,
) -> None:
    """Render a consistently sized, downloadable table with useful pinned columns."""
    number_formats = number_formats or {}
    widths = {
        "Occupation": "large", "Task": "large", "Major group": "large",
        "SOC": "small", "Task ID": "small", "Rank": "small",
        "Priority score": "small", "Largest rank move": "small",
        "Top-20 status": "medium", "Dominant mode": "medium",
        "Component": "medium", "Weight": "small",
        "Within-filter percentile": "medium", "Weighted points": "small",
    }
    config: dict[str, Any] = {}
    for column in frame.columns:
        width = widths.get(column, "medium")
        pinned = column == "Occupation"
        if column in number_formats:
            config[column] = st.column_config.NumberColumn(
                format=number_formats[column], width=width, pinned=pinned
            )
        elif pd.api.types.is_numeric_dtype(frame[column]):
            config[column] = st.column_config.NumberColumn(width=width, pinned=pinned)
        else:
            config[column] = st.column_config.TextColumn(
                width=width, pinned=pinned
            )

    displayed = frame.copy()
    for column in wrap_columns:
        if column in displayed:
            displayed[column] = displayed[column].map(
                lambda value: fill(str(value), width=64) if pd.notna(value) else value
            )
    st.dataframe(
        displayed, width="stretch", hide_index=True, column_config=config,
        row_height=110 if wrap_columns else 36,
    )
    csv_frame = download_frame if download_frame is not None else frame
    st.download_button(
        "Download CSV", data=csv_frame.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{key}.csv", mime="text/csv", key=f"download_{key}",
    )


def occupation_chart_html(rows: pd.DataFrame, kind: str) -> str:
    """Render occupation charts with a fixed label column and wrapping labels."""
    title = "Priority score (0-100)" if kind == "priority" else "Share of measured interactions"
    ticks = "".join(f"<span>{tick}</span>" if kind == "priority" else f"<span>{tick}%</span>" for tick in (0, 25, 50, 75, 100))
    chart_class = "occupation-chart mode-chart" if kind == "mode" else "occupation-chart"
    parts = [
        f'<div class="{chart_class}" role="group">',
        '<div class="occupation-chart-scale"><span>Occupation</span>'
        f'<div><div class="occupation-chart-scale-title">{escape(title)}</div>'
        f'<div class="occupation-chart-ticks">{ticks}</div></div></div>',
    ]
    if kind == "mode":
        colors = {"Augmentation": "#4c9be8", "Automation": "#ff646b", "Other / filtered": "#a8b2c1"}
        parts.append('<div class="occupation-chart-legend">' + "".join(
            f'<span><i class="occupation-chart-swatch" style="background:{color}"></i>{name}</span>'
            for name, color in colors.items()
        ) + "</div>")
        for _, row in rows.iterrows():
            label = escape(str(row["display_label"] if "display_label" in row.index else row["occupation_title"]))
            exposure = row.get("observed_exposure")
            exposure_text = "Unavailable" if pd.isna(exposure) else f"{float(exposure):.1f}%"
            segments = []
            for name, color in colors.items():
                value = row.get(name)
                width = max(0.0, min(100.0, float(value) * 100)) if pd.notna(value) else 0.0
                if width:
                    segments.append(
                        f'<div class="occupation-chart-bar" style="width:{width:.4f}%;background:{color}" '
                        f'title="{name}: {width:.1f}%"></div>'
                    )
            parts.append(
                '<div class="occupation-chart-row">'
                f'<div class="occupation-chart-label">{label}<div class="occupation-chart-exposure">Observed exposure: {exposure_text}</div></div>'
                f'<div class="occupation-chart-track" aria-label="{label}: interaction shares">{"".join(segments)}</div>'
                '</div>'
            )
    else:
        for _, row in rows.iterrows():
            label = escape(str(row["display_label"] if "display_label" in row.index else row["occupation_title"]))
            score = max(0.0, min(100.0, float(row["priority_score"])))
            parts.append(
                '<div class="occupation-chart-row">'
                f'<div class="occupation-chart-label">{label}</div>'
                '<div class="occupation-chart-score">'
                f'<div class="occupation-chart-track"><div class="occupation-chart-bar" '
                f'style="width:{score:.4f}%;background:#1976d2" title="{score:.1f}"></div></div>'
                f'<span class="occupation-chart-value">{score:.1f}</span></div></div>'
            )
    parts.append("</div>")
    return "".join(parts)


def reset_filters() -> None:
    for key in ("groups", "search", "employment_enabled", "minimum_employment", "growth_enabled", "growth_bounds", "exposure_enabled", "exposure_bounds", "modes", "include_incomplete", "top_n"):
        st.session_state.pop(key, None)
    st.rerun()


st.markdown('<div class="eyebrow">Workforce strategy | AI enablement</div>', unsafe_allow_html=True)
st.title("AI Workforce Priority Dashboard")
st.markdown('<div class="lede">The Implementation Priority Score is a prioritization aid for deciding where to investigate AI task usage first. Employment and annual openings both represent workforce scale, so both contribute to the score.</div>', unsafe_allow_html=True)
st.warning("Observed exposure describes Claude usage in the source data. It is not a measure of automation, displacement, or job-loss risk.")

try:
    occupations, tasks, validation = load_data()
except Exception as exc:
    st.error(f"Dashboard data could not be loaded or validated: {exc}")
    st.stop()

group_options = occupations[["major_group_code", "major_group_title"]].drop_duplicates().sort_values("major_group_code")
group_labels = {row.major_group_code: f"{row.major_group_code} | {row.major_group_title}" for row in group_options.itertuples(index=False)}
growth_min = float(occupations["employment_growth_pct"].min())
growth_max = float(occupations["employment_growth_pct"].max())
exposure_min = float(occupations["observed_exposure"].min())
exposure_max = float(occupations["observed_exposure"].max())

with st.sidebar:
    st.markdown("### Explore occupations")
    if st.button("Reset all filters", width="stretch"):
        reset_filters()
    selected_groups = st.multiselect("Major occupation groups", list(group_labels), format_func=lambda code: group_labels[code], key="groups", help="Leave blank to include every group.")
    search = st.text_input("Occupation or SOC search", key="search", placeholder="e.g. nurses or 29-1141")
    employment_enabled = st.checkbox("Set minimum employment", key="employment_enabled")
    minimum_employment = st.number_input("Base-year employment", min_value=0, value=100_000, step=10_000, disabled=not employment_enabled, key="minimum_employment", help="Occupations below this level are excluded.")
    growth_enabled = st.checkbox("Filter by projected growth", key="growth_enabled")
    growth_bounds = st.slider(
        "Projected employment growth (%)", growth_min, growth_max,
        (growth_min, growth_max), key="growth_bounds", disabled=not growth_enabled,
    )
    exposure_enabled = st.checkbox("Filter by observed exposure", key="exposure_enabled")
    exposure_bounds = st.slider(
        "Observed exposure", exposure_min, exposure_max,
        (exposure_min, exposure_max), format="%.2f", key="exposure_bounds",
        disabled=not exposure_enabled,
        help="Scale is 0 to 1; for example, 0.25 is 25%.",
    )
    selected_modes = st.multiselect("Dominant mode", ["augmentation", "automation", "balanced"], key="modes", help="Choosing modes excludes occupations with unavailable mode data.")
    include_incomplete = st.checkbox("Include occupations with incomplete scores", key="include_incomplete", help="Incomplete occupations remain visible without a score or rank.")
    top_n = st.slider("Occupations in score chart", 5, 50, 25, key="top_n", help="Limits the chart only; the ranking table contains all eligible rows.")
    st.markdown("### Score weights")
    weight_defaults = {"exposure": 45, "employment": 25, "growth": 15, "openings": 15}
    weight_labels = {
        "exposure": "Observed exposure",
        "employment": "Base-year employment",
        "growth": "Projected growth",
        "openings": "Annual openings",
    }
    if st.button("Reset score weights to 45 / 25 / 15 / 15", width="stretch"):
        for name, default in weight_defaults.items():
            st.session_state[f"weight_{name}"] = default
        st.rerun()
    raw_weights = {
        name: st.slider(label, 0, 100, default, 5, key=f"weight_{name}")
        for name, default in weight_defaults.items()
        for label in [weight_labels[name]]
    }
    if sum(raw_weights.values()) == 0:
        st.warning("At least one weight must be above zero. Default weights are being used.")
        normalized_weights = backend.normalize_score_weights()
    else:
        normalized_weights = backend.normalize_score_weights(raw_weights)
    normalized_label = " | ".join(
        f"{weight_labels[name]} {value:.0%}" for name, value in normalized_weights.items()
    )
    st.caption(f"Normalized to 100%: {normalized_label}")

filters: dict[str, Any] = {
    "major_groups": selected_groups or None,
    "search": search or None,
    "min_employment": minimum_employment if employment_enabled else None,
    "growth_range": growth_bounds if growth_enabled else None,
    "exposure_range": exposure_bounds if exposure_enabled else None,
    "dominant_modes": selected_modes,
}
try:
    eligible = backend.filter_occupations(occupations, **filters)
    ranking = backend.rank_occupations(eligible, top_n=None, include_incomplete=include_incomplete, weights=normalized_weights)
    stability = backend.rank_stability(eligible, normalized_weights)
    key_takeaways = backend.build_key_takeaways(eligible, ranking)
    ranking_visual = ranking.head(top_n).copy()
    summary = backend.calculate_summary_metrics(eligible)
    mode_data = backend.get_mode_breakdown(eligible)
    scatter = backend.get_exposure_growth_scatter(eligible)
except Exception as exc:
    st.error(f"Could not apply the selected filters: {exc}")
    st.stop()

active_filters: list[str] = []
if selected_groups:
    active_filters.append(f"Major groups: {', '.join(group_labels[code] for code in selected_groups)}")
if search:
    active_filters.append(f"Search: {search}")
if employment_enabled:
    active_filters.append(f"Employment at least {minimum_employment:,}")
if growth_enabled:
    active_filters.append(f"Growth {growth_bounds[0]:g}% to {growth_bounds[1]:g}%")
if exposure_enabled:
    active_filters.append(f"Exposure {exposure_bounds[0]:.0%} to {exposure_bounds[1]:.0%}")
if selected_modes:
    active_filters.append(f"Dominant mode: {', '.join(mode.title() for mode in selected_modes)}")
if include_incomplete:
    active_filters.append("Include occupations with incomplete scores")
st.subheader(f"{len(eligible):,} occupations match")
st.caption("Active filters: " + ("; ".join(active_filters) if active_filters else "None; all occupations are included."))
st.caption(f"{int(ranking['priority_score_available'].sum()):,} occupations have complete scores | Validated {validation['occupation_rows']:,} occupations and {validation['task_rows']:,} task rows.")
kpis = st.columns(4)
kpis[0].metric("Occupations analyzed", fmt(summary["occupations_analyzed"]))
kpis[1].metric("Median observed exposure", pct(summary["median_observed_exposure"]))
kpis[2].metric("Employment represented", fmt(summary["employment_represented"]))
growth_kpi = summary["median_projected_growth_pct"]
kpis[3].metric("Median projected growth", f"{fmt(growth_kpi, 1)}%" if pd.notna(growth_kpi) else "Unavailable")

overview_tab, detail_tab, compare_tab, notes_tab = st.tabs(["Overview", "Occupation detail", "Compare", "Definitions & sources"])

with overview_tab:
    with st.container(border=True):
        st.subheader("Key takeaways")
        for takeaway in key_takeaways:
            st.markdown(f"- {takeaway}")

    st.subheader("Priority ranking")
    st.caption("Scores combine weighted percentile ranks within the current filters and are not comparable across filter settings. One row represents one six digit SOC occupation; use the SOC code to distinguish occupations within a repeated major group.")
    scored = ranking_visual[ranking_visual["priority_score_available"]]
    if scored.empty:
        st.info("No complete scores match these filters. Adjust a filter or include incomplete scores.")
    else:
        scored = scored.copy()
        scored["display_label"] = scored.apply(lambda row: f"{row['occupation_title']} | {row['soc_code']}", axis=1)
        st.markdown(occupation_chart_html(scored, "priority"), unsafe_allow_html=True)

    st.subheader("Exposure and projected growth")
    st.caption("Each point is one occupation. Point size represents base-year employment on a square-root scale; dashed lines mark 0% growth and median exposure. Missing exposure appears in the Unavailable band.")
    # Missing exposure remains visible in its own labeled x-axis band.
    points = scatter.dropna(subset=["employment_growth_pct"]).copy()
    if points.empty:
        st.info("No occupations have both exposure and growth data in this view.")
    else:
        score_by_soc = ranking.set_index("soc_code")["priority_score"]
        points["priority_score"] = points["soc_code"].map(score_by_soc)
        points["exposure_available"] = points["observed_exposure"].notna()
        points["exposure_percent"] = points["observed_exposure"] * 100
        points["exposure_plot"] = points["exposure_percent"].where(points["exposure_available"], 105.0)
        points["chart_mode"] = points["dominant_mode"].fillna("Unavailable").astype("string").str.title()
        points.loc[~points["exposure_available"], "chart_mode"] = "Unavailable"
        points["chart_mode"] = pd.Categorical(
            points["chart_mode"],
            categories=["Augmentation", "Automation", "Balanced", "Unavailable"],
        )
        points["exposure_display"] = points["exposure_percent"].map(
            lambda value: f"{value:.1f}%" if pd.notna(value) else "Unavailable"
        )
        points["priority_display"] = points["priority_score"].map(
            lambda value: f"{value:.1f}" if pd.notna(value) else "Unavailable"
        )
        points["employment_display"] = points["employment_base_year"].map(
            lambda value: f"{value:,.0f}" if pd.notna(value) else "Unavailable"
        )
        median_exposure = float(eligible["observed_exposure"].median() * 100)
        scatter_base = alt.Chart(points).encode(
            x=alt.X(
                "exposure_plot:Q", title="Observed exposure (%)",
                scale=alt.Scale(domain=[-5, 115]),
                axis=alt.Axis(
                    values=[0, 25, 50, 75, 100, 105],
                    labelExpr="datum.value === 105 ? 'Unavailable' : datum.label",
                ),
            ),
            y=alt.Y("employment_growth_pct:Q", title="Projected employment growth (%)"),
            color=alt.Color(
                "chart_mode:N", title="Dominant mode",
                scale=alt.Scale(
                    domain=["Augmentation", "Automation", "Balanced", "Unavailable"],
                    range=["#2878B5", "#E45756", "#54A24B", "#8A929B"],
                ),
                legend=alt.Legend(orient="bottom"),
            ),
            size=alt.Size(
                "employment_base_year:Q", title="Base-year employment",
                scale=alt.Scale(type="sqrt", range=[35, 900]),
                legend=alt.Legend(orient="bottom"),
            ),
            tooltip=[
                alt.Tooltip("occupation_title:N", title="Occupation"),
                alt.Tooltip("soc_code:N", title="SOC"),
                alt.Tooltip("exposure_display:N", title="Observed exposure"),
                alt.Tooltip("employment_growth_pct:Q", title="Projected growth (%)", format=".1f"),
                alt.Tooltip("employment_display:N", title="Base-year employment"),
                alt.Tooltip("priority_display:N", title="Priority score"),
            ],
        )
        scatter_marks = scatter_base.mark_circle(opacity=0.72, stroke="#FFFFFF", strokeWidth=0.6)
        zero_growth = alt.Chart(pd.DataFrame({"growth_zero": [0]})).mark_rule(
            color="#64748B", strokeDash=[5, 4],
        ).encode(y="growth_zero:Q")
        median_line = alt.Chart(pd.DataFrame({"median_exposure": [median_exposure]})).mark_rule(
            color="#7C3AED", strokeDash=[5, 4],
        ).encode(x="median_exposure:Q")
        figure = (scatter_marks + zero_growth + median_line).properties(height=520)
        st.altair_chart(figure, width="stretch")


    with st.expander("Explore interaction modes", expanded=False):
        st.subheader("Mode shares")
        st.caption("Other / filtered shows observed interactions that are neither augmentation nor automation.")
        supported = mode_data.dropna(subset=["filtered_share"]).copy()
        if supported.empty:
            st.info("Mode shares are unavailable for these occupations.")
        else:
            mode_top_n = st.select_slider("Occupations shown", options=[5, 10, 15, 20, 30, 50], value=20, key="mode_top_n")
            supported = supported.merge(eligible[["soc_code", "observed_exposure"]], on="soc_code", how="left")
            supported["display_label"] = supported.apply(lambda row: f"{row['occupation_title']} | {row['soc_code']}", axis=1)
            modes = supported.nlargest(mode_top_n, "augmentation_share")[["display_label", "observed_exposure", "augmentation_share", "automation_share", "filtered_share"]].copy()
            modes["observed_exposure"] *= 100
            modes.columns = ["display_label", "observed_exposure", "Augmentation", "Automation", "Other / filtered"]
            st.markdown(occupation_chart_html(modes, "mode"), unsafe_allow_html=True)

    st.subheader("All eligible occupations")
    st.caption("Repeated major-group names are category labels. Each row is unique by SOC code.")
    table = ranking[["rank", "occupation_title", "soc_code", "major_group_title", "priority_score", "observed_exposure", "employment_base_year", "employment_growth_pct", "annual_openings", "median_annual_wage", "dominant_mode"]].rename(columns={
        "rank": "Rank", "occupation_title": "Occupation", "soc_code": "SOC", "major_group_title": "Major group",
        "priority_score": "Priority score", "observed_exposure": "Exposure (%)", "employment_base_year": "Employment",
        "employment_growth_pct": "Growth (%)", "annual_openings": "Annual openings", "median_annual_wage": "Median annual wage",
        "dominant_mode": "Dominant mode",
    })
    table["Exposure (%)"] = table["Exposure (%)"] * 100
    render_table(table, "occupation_ranking", number_formats={
        "Priority score": "%.1f", "Exposure (%)": "%.1f%%",
        "Employment": "%,.0f", "Growth (%)": "%.1f%%",
        "Annual openings": "%,.0f", "Median annual wage": "$%,.0f",
    })

    with st.expander("Rank stability across alternative score weights", expanded=False):
        st.caption("Ranks use the same filtered occupations with complete inputs in every scenario. Alternatives are equal weights, exposure only, and exposure plus growth at 50% each. Robust top 20 means an occupation stays in the top 20 under all four sets of weights, including your current settings.")
        if stability.empty:
            st.info("No occupations with complete score inputs match the current filters.")
        else:
            stability_view = stability.rename(columns={
                    "soc_code": "SOC", "occupation_title": "Occupation",
                    "Current rank": "Current rank", "Equal weights rank": "Equal weights",
                    "Exposure-only rank": "Exposure only", "Exposure + growth rank": "Exposure + growth",
                    "Largest rank move": "Largest rank move", "Top-20 status": "Top-20 status",
                })
            render_table(stability_view, "rank_stability", number_formats={
                "Current rank": "%d", "Equal weights": "%d", "Exposure only": "%d",
                "Exposure + growth": "%d", "Largest rank move": "%d",
            })

with detail_tab:
    st.subheader("Occupation drill-down")
    if eligible.empty:
        st.info("No occupation matches the current filters.")
    else:
        choices = eligible.sort_values("occupation_title").reset_index(drop=True)
        labels = {occupation_label(row): row["soc_code"] for _, row in choices.iterrows()}
        default_soc = ranking.iloc[0]["soc_code"] if not ranking.empty else choices.iloc[0]["soc_code"]
        label_list = list(labels)
        default_label = next(text for text, code in labels.items() if code == default_soc)
        selected_label = st.selectbox("Select an eligible occupation", label_list, index=label_list.index(default_label), key="detail_occupation")
        selected_soc = labels[selected_label]
        # The same filtered set keeps drill-down score components consistent with the ranking.
        detail = backend.get_occupation_detail(eligible, tasks, selected_soc, weights=normalized_weights)
        row = detail["occupation"]
        st.markdown(f"### {row['occupation_title']}  \n{row['major_group_title']} | SOC {selected_soc}")
        metrics = st.columns(3)
        metrics[0].metric("Priority score", fmt(row.get("priority_score"), 1))
        metrics[1].metric("Observed exposure", pct(row.get("observed_exposure")))
        metrics[2].metric("Base-year employment", fmt(row.get("employment_base_year")))
        labor_metrics = st.columns(4)
        labor_metrics[0].metric("Projected employment", fmt(row.get("employment_projection_year")))
        growth = row.get("employment_growth_pct")
        labor_metrics[1].metric("Projected growth", f"{fmt(growth, 1)}%" if pd.notna(growth) else "Unavailable")
        labor_metrics[2].metric("Annual openings", fmt(row.get("annual_openings")))
        wage = row.get("median_annual_wage")
        labor_metrics[3].metric("Median annual wage", "$" + fmt(wage) if pd.notna(wage) else "Unavailable")
        mode_metrics = st.columns(3)
        mode_metrics[0].metric("Augmentation share", pct(row.get("augmentation_share")))
        mode_metrics[1].metric("Automation share", pct(row.get("automation_share")))
        mode = row.get("dominant_mode")
        mode_metrics[2].metric("Dominant mode", str(mode).title() if pd.notna(mode) else "Unavailable")
        if row.get("priority_score_available"):
            st.markdown("#### How the score is built")
            components = pd.DataFrame([{"Component": name.title(), "Weight": item["weight"], "Within-filter percentile": item["percentile"], "Weighted points": item["contribution"]} for name, item in detail["score_components"].items()])
            components["Weight"] *= 100
            components["Within-filter percentile"] *= 100
            render_table(components, f"score_components_{selected_soc}", number_formats={
                "Weight": "%.0f%%", "Within-filter percentile": "%.1f%%",
                "Weighted points": "%.1f",
            })
        else:
            st.info("A score is unavailable because one or more required inputs are missing.")
        st.markdown("#### Tasks associated with this occupation")
        task_rows = detail["tasks"]
        if not task_rows:
            st.info("No mapped task rows are available for this occupation.")
        else:
            task_frame = pd.DataFrame(task_rows)
            task_sort = st.radio("Sort tasks by", ["Penetration", "Task name"], horizontal=True)
            if task_sort == "Task name":
                task_frame = task_frame.sort_values("task", na_position="last")
            task_frame = task_frame[["task_id", "task", "penetration", "augmentation_share", "automation_share", "dominant_mode"]].rename(columns={
                "task_id": "Task ID", "task": "Task", "penetration": "Penetration",
                "augmentation_share": "Augmentation", "automation_share": "Automation", "dominant_mode": "Dominant mode",
            })
            task_frame[["Penetration", "Augmentation", "Automation"]] *= 100
            task_download = task_frame.copy()
            task_display = task_frame.copy()
            render_table(task_display, f"tasks_{selected_soc}", number_formats={
                "Penetration": "%.1f%%", "Augmentation": "%.1f%%", "Automation": "%.1f%%",
            }, wrap_columns=("Task",), download_frame=task_download)

with compare_tab:
    st.subheader("Compare occupations side by side")
    if eligible.empty:
        st.info("No occupation matches the current filters.")
    else:
        choices = eligible.sort_values("occupation_title").reset_index(drop=True)
        compare_labels = {occupation_label(row): row["soc_code"] for _, row in choices.iterrows()}
        current_detail_label = st.session_state.get("detail_occupation")
        if current_detail_label not in compare_labels:
            default_comparison_labels = [
                occupation_label(row)
                for _, row in ranking.head(3).iterrows()
            ]
        else:
            default_comparison_labels = [current_detail_label]
        previous_compare_labels = st.session_state.get("compare_occupations")
        if previous_compare_labels is None:
            st.session_state["compare_occupations"] = default_comparison_labels
        else:
            st.session_state["compare_occupations"] = [
                label for label in previous_compare_labels if label in compare_labels
            ]
        selected = st.multiselect(
            "Choose up to five occupations", list(compare_labels),
            max_selections=5, key="compare_occupations",
        )
        if selected:
            codes = [compare_labels[value] for value in selected]
            ordered = backend.rank_occupations(eligible, top_n=None, include_incomplete=True, weights=normalized_weights)
            comparison = ordered[ordered["soc_code"].isin(codes)][["occupation_title", "soc_code",
                "rank", "priority_score", "observed_exposure", "employment_base_year", "employment_growth_pct",
                "annual_openings", "augmentation_share", "automation_share", "dominant_mode",
            ]]
            comparison.columns = ["Occupation", "SOC", "Rank", "Priority score", "Observed exposure (%)", "Employment", "Projected growth (%)", "Annual openings", "Augmentation", "Automation", "Dominant mode"]
            comparison[["Observed exposure (%)", "Augmentation", "Automation"]] *= 100
            render_table(comparison, "occupation_comparison", number_formats={
                "Rank": "%d", "Priority score": "%.1f", "Observed exposure (%)": "%.1f%%",
                "Employment": "%,.0f", "Projected growth (%)": "%.1f%%",
                "Annual openings": "%,.0f", "Augmentation": "%.1f%%", "Automation": "%.1f%%",
            })

            st.markdown("#### Compare key measures")
            st.caption("Green marks the highest value and red the lowest within the selected occupations; color describes the value, not whether it is favorable.")
            chart_source = ordered[ordered["soc_code"].isin(codes)].copy()
            chart_source["full_label"] = chart_source.apply(
                lambda row: f"{row['occupation_title']} | {row['soc_code']}", axis=1
            )
            chart_source["label"] = chart_source.apply(
                lambda row: f"{row['soc_code']} | {row['occupation_title'][:24]}"
                + ("..." if len(row["occupation_title"]) > 24 else ""), axis=1
            )
            compare_metrics = [
                ("Observed exposure (%)", "observed_exposure", 100.0, "%"),
                ("Projected growth (%)", "employment_growth_pct", 1.0, "%"),
                ("Annual openings", "annual_openings", 1.0, "jobs"),
                ("Augmentation share (%)", "augmentation_share", 100.0, "%"),
                ("Automation share (%)", "automation_share", 100.0, "%"),
            ]
            compare_columns = st.columns(2)
            for metric_index, (metric_title, source_column, multiplier, unit) in enumerate(compare_metrics):
                metric_frame = chart_source[["label", "full_label", source_column]].copy()
                metric_frame["value"] = metric_frame[source_column] * multiplier
                metric_frame = metric_frame.dropna(subset=["value"])
                if metric_frame.empty:
                    continue
                low, high = metric_frame["value"].min(), metric_frame["value"].max()
                metric_frame["extreme"] = "Other"
                if low == high:
                    metric_frame["extreme"] = "Highest and lowest"
                else:
                    metric_frame.loc[metric_frame["value"].eq(high), "extreme"] = "Highest"
                    metric_frame.loc[metric_frame["value"].eq(low), "extreme"] = "Lowest"
                metric_chart = alt.Chart(metric_frame).mark_bar(cornerRadiusEnd=3).encode(
                    x=alt.X("value:Q", title=metric_title),
                    y=alt.Y("label:N", title=None, sort="-x", axis=alt.Axis(labelLimit=190, labelFontSize=10)),
                    color=alt.Color(
                        "extreme:N", legend=None,
                        scale=alt.Scale(
                            domain=["Highest", "Lowest", "Other", "Highest and lowest"],
                            range=["#2E8B57", "#D9534F", "#9AA5B1", "#7A6FAC"],
                        ),
                    ),
                    tooltip=[
                        alt.Tooltip("full_label:N", title="Occupation"),
                        alt.Tooltip("value:Q", title=metric_title, format=",.1f"),
                    ],
                ).properties(title=metric_title, height=max(140, 58 * len(metric_frame)))
                with compare_columns[metric_index % 2]:
                    st.altair_chart(metric_chart, width="stretch")
        else:
            st.caption("Choose occupations to compare their measures.")

with notes_tab:
    st.subheader("How to read this dashboard")
    st.markdown(
        """
        **Implementation Priority Score** is an investigation aid, not a risk score.
        It combines within-filter percentiles: 45% observed exposure, 25% base-year
        employment, 15% projected growth, and 15% annual openings. Scores are
        recalculated whenever eligibility filters change. Augmentation and
        automation are displayed separately and do not enter the score.

        **Mode shares** are penetration-weighted among tasks with documented mode
        data. Their sum may be below 100% because filtered interactions are
        excluded. Missing mode coverage stays unavailable.

        **Task penetration** describes observed task usage in the Anthropic data.
        Task matching uses deterministic normalized task descriptions. Missing
        inputs are not treated as zero.
        """
    )
    st.markdown("#### Limitations")
    st.markdown("- Anthropic data reflects observed Claude usage, not all AI tools or workers.\n- Exposure is not automation, displacement, or job loss.\n- Task mapping and occupational crosswalks can be imperfect.\n- BLS projections are estimates.\n- Score weights are policy choices and should be interpreted transparently.")
    st.markdown("#### Data and provenance")
    st.markdown(
        "**Files loaded by the app**\n"
        "- `data/processed/occupation_dashboard.csv` (one row per six-digit SOC)\n"
        "- `data/processed/occupation_tasks.csv` (one row per valid O*NET occupation-task pair)\n\n"
        "**Anthropic Economic Index and O*NET inputs**\n"
        "- Task statements, SOC structure, and task interaction categories use the "
        "Anthropic Economic Index `release_2025_03_27` ([release files](https://huggingface.co/datasets/Anthropic/EconomicIndex/tree/main/release_2025_03_27); "
        "[release notes](https://huggingface.co/datasets/Anthropic/EconomicIndex/blob/main/release_2025_03_27/README.md)). "
        "This release was dated 2025-03-27; local retrieval date is not recorded.\n"
        "- Source files in the reproducible pipeline: `data/raw/onet_task_statements.csv`, "
        "`data/raw/SOC_Structure.csv`, and `data/raw/automation_vs_augmentation_by_task.csv`.\n"
        "- Observed exposure and task penetration are supplied locally as "
        "`cleaned/job_exposure_cleaned.csv` (756 rows x 3 columns; SHA-256 "
        "`4f0a3adf5feeb2ec5f5d02ab18cc5e851a2a4b8470bde84c0c9335017be12d68`) and "
        "`cleaned/task_penetration_cleaned.csv` (17,998 rows x 2 columns; SHA-256 "
        "`85bee872db1d55d3e9a7f4e89da5ae4a5d59aa8ec875d728fbf4b7d820984616`). "
        "Their file-level upstream versions and retrieval dates are not recorded. "
        "Upstream release/date not independently verified.\n\n"
        "**Bureau of Labor Statistics**\n"
        "- `data/raw/occupation.xlsx`, Table 1.2, *Occupational projections and worker characteristics, 2025-35*; "
        "projection period: 2025-2035. The BLS lists these projections as released on 2026-08-27; "
        "local workbook retrieval date is not recorded ([Table 1.2](https://www.bls.gov/emp/tables/occupational-projections-and-characteristics.htm); "
        "[occupational projection data](https://www.bls.gov/emp/data/occupational-data.htm); "
        "[release information](https://www.bls.gov/emp/frequently-asked-questions.htm))."
    )
    with st.expander("Validation details"):
        st.json(validation)
