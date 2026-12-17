import json
import sys
from pathlib import Path

import duckdb
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, "/app/jobs")
from inventory_engine import allocation

P = Path("/app/output")

st.set_page_config(
    page_title="Kho thông minh",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --bg-canvas: #f4f6fb;
    --bg-card: #ffffff;
    --border-subtle: #e2e8f0;
    --text-primary: #0f172a;
    --text-secondary: #475569;
    --text-muted: #64748b;
    --accent-blue: #2563eb;
    --accent-teal: #0d9488;
    --accent-amber: #d97706;
    --accent-rose: #e11d48;
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    font-size: 16px;
    color: var(--text-primary);
}

/* SKU search: visible border and keyboard focus. */
[data-testid="stTextInput"]:has(input[aria-label="Tìm mã SKU"]) [data-baseweb="input"] {
    border: 1px solid #94a3b8 !important;
    border-radius: 8px !important;
    background-color: #ffffff !important;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
[data-testid="stTextInput"]:has(input[aria-label="Tìm mã SKU"]) [data-baseweb="input"]:hover {
    border-color: #64748b !important;
}
[data-testid="stTextInput"]:has(input[aria-label="Tìm mã SKU"]) [data-baseweb="input"]:focus-within {
    border-color: #2563eb !important;
    box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.15) !important;
}

/* App background */
[data-testid="stAppViewContainer"] {
    background-color: var(--bg-canvas);
}

[data-testid="stHeader"] {
    background-color: rgba(244, 246, 251, 0.85);
    backdrop-filter: blur(8px);
}

.block-container,
[data-testid="stMainBlockContainer"] {
    padding-top: 3.75rem;
    padding-bottom: 2rem;
    padding-left: 1.5rem;
    padding-right: 1.5rem;
    max-width: 100%;
}

[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
    font-size: 0.98rem;
    line-height: 1.6;
}

[data-testid="stCaptionContainer"] {
    font-size: 0.88rem !important;
    color: var(--text-muted) !important;
}

/* Top compact header */
.top-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 0.95rem 1.35rem;
    margin-bottom: 1rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}
.top-bar-title {
    font-size: 1.45rem;
    font-weight: 700;
    color: var(--text-primary);
    letter-spacing: -0.02em;
    margin: 0;
}
.top-bar-sub {
    font-size: 0.9rem;
    color: var(--text-muted);
    margin: 0.15rem 0 0 0;
}
.pill-group {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
}
.status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    color: #334155;
    padding: 0.3rem 0.75rem;
    border-radius: 999px;
    font-size: 0.85rem;
    font-weight: 500;
}
.status-pill strong {
    color: #1d4ed8;
    font-weight: 600;
}

/* KPI Metric Cards */
[data-testid="stMetric"] {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 1.05rem 1.2rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}
[data-testid="stMetric"]:hover {
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.07);
}
[data-testid="stElementContainer"]:has(.kpi-anchor) + [data-testid="stHorizontalBlock"] > div:nth-child(1) [data-testid="stMetric"] {
    background: linear-gradient(135deg, #eff6ff 0%, #ffffff 100%);
    border-color: #bfdbfe;
    border-top: 4px solid #2563eb;
}
[data-testid="stElementContainer"]:has(.kpi-anchor) + [data-testid="stHorizontalBlock"] > div:nth-child(1) [data-testid="stMetricValue"] {
    color: #1d4ed8;
}
[data-testid="stElementContainer"]:has(.kpi-anchor) + [data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetric"] {
    background: linear-gradient(135deg, #f0fdfa 0%, #ffffff 100%);
    border-color: #99f6e4;
    border-top: 4px solid #0d9488;
}
[data-testid="stElementContainer"]:has(.kpi-anchor) + [data-testid="stHorizontalBlock"] > div:nth-child(2) [data-testid="stMetricValue"] {
    color: #0f766e;
}
[data-testid="stElementContainer"]:has(.kpi-anchor) + [data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetric"] {
    background: linear-gradient(135deg, #fffbeb 0%, #ffffff 100%);
    border-color: #fde68a;
    border-top: 4px solid #d97706;
}
[data-testid="stElementContainer"]:has(.kpi-anchor) + [data-testid="stHorizontalBlock"] > div:nth-child(3) [data-testid="stMetricValue"] {
    color: #b45309;
}
[data-testid="stElementContainer"]:has(.kpi-anchor) + [data-testid="stHorizontalBlock"] > div:nth-child(4) [data-testid="stMetric"] {
    background: linear-gradient(135deg, #f5f3ff 0%, #ffffff 100%);
    border-color: #ddd6fe;
    border-top: 4px solid #7c3aed;
}
[data-testid="stElementContainer"]:has(.kpi-anchor) + [data-testid="stHorizontalBlock"] > div:nth-child(4) [data-testid="stMetricValue"] {
    color: #6d28d9;
}
[data-testid="stMetricLabel"] {
    font-size: 0.86rem;
    font-weight: 600;
    color: var(--text-muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
[data-testid="stMetricValue"] {
    font-size: 2rem;
    font-weight: 700;
    color: var(--text-primary);
    letter-spacing: -0.02em;
}
[data-testid="stMetricDelta"] {
    font-size: 0.88rem;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 0.35rem;
    background-color: #e2e8f0;
    padding: 0.32rem;
    border-radius: 12px;
    margin-bottom: 0.75rem;
}
.stTabs [data-baseweb="tab"] {
    height: 2.75rem;
    border-radius: 9px;
    padding: 0 1.2rem;
    font-weight: 700 !important;
    font-size: 1rem;
    color: #334155;
    background: transparent;
}
.stTabs [data-baseweb="tab"] p {
    font-weight: 700 !important;
    font-size: 1rem !important;
}
.stTabs [aria-selected="true"] {
    background-color: #ffffff !important;
    color: #1d4ed8 !important;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
}

/* Content Cards */
.ui-card {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 1.1rem 1.25rem;
    margin-bottom: 1rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}
.ui-card-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 0 0 0.6rem 0;
}

/* Policy Comparison Card */
.policy-card {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 1.15rem 1.3rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}
.policy-card.proposed {
    border-top: 4px solid var(--accent-blue);
}
.policy-card.baseline {
    border-top: 4px solid #64748b;
}
.policy-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.85rem;
}
.policy-name {
    font-size: 1.1rem;
    font-weight: 700;
    color: var(--text-primary);
}
.policy-tag {
    font-size: 0.8rem;
    font-weight: 600;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    background: #eff6ff;
    color: #1d4ed8;
}
.policy-tag.muted {
    background: #f1f5f9;
    color: #475569;
}
.policy-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 0.75rem;
}
.policy-stat-label {
    font-size: 0.82rem;
    color: var(--text-muted);
}
.policy-stat-val {
    font-size: 1.25rem;
    font-weight: 700;
    color: var(--text-primary);
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #ffffff;
    border-right: 1px solid var(--border-subtle);
}
.meter-box {
    background: #f8fafc;
    border: 1px solid var(--border-subtle);
    border-radius: 10px;
    padding: 0.75rem 0.9rem;
    margin: 0.5rem 0 0.9rem 0;
}
.meter-row {
    display: flex;
    justify-content: space-between;
    font-size: 0.86rem;
    color: #334155;
    margin-bottom: 0.35rem;
}
.meter-track {
    width: 100%;
    height: 7px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
    margin-bottom: 0.6rem;
}
.meter-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #2563eb, #38bdf8);
}
.meter-fill.warn {
    background: linear-gradient(90deg, #f59e0b, #ef4444);
}
.meter-fill.teal {
    background: linear-gradient(90deg, #0d9488, #2dd4bf);
}

/* Plotly chart wrapper */
[data-testid="stPlotlyChart"] {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    padding: 0.6rem 0.75rem 0.25rem 0.75rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}

/* Styled scrollable HTML table */
.styled-table-wrap {
    overflow-x: auto;
    background: #ffffff;
    border: 1px solid var(--border-subtle);
    border-radius: 14px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    margin-bottom: 0.75rem;
}
.styled-table-wrap table {
    width: 100%;
    border-collapse: collapse;
    font-size: 14px;
}
.styled-table-wrap thead th {
    position: sticky;
    top: 0;
    z-index: 2;
    background: #eff6ff;
    color: #1d4ed8;
    font-weight: 700;
    font-size: 15.5px;
    padding: 0.72rem 0.85rem;
    text-align: left;
    border-bottom: 2px solid #bfdbfe;
    white-space: nowrap;
}
.styled-table-wrap tbody td {
    padding: 0.58rem 0.85rem;
    border-bottom: 1px solid #f1f5f9;
    color: #1e293b;
    white-space: nowrap;
}
.styled-table-wrap tbody tr:nth-child(even) {
    background-color: #f8fafc;
}
.styled-table-wrap tbody tr:hover {
    background-color: #eff6ff;
}

/* Pagination bar matching reference */
[data-testid="stElementContainer"]:has(.pg-nav-anchor) + [data-testid="stHorizontalBlock"] {
    align-items: center;
}
[data-testid="stElementContainer"]:has(.pg-nav-anchor) + [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] {
    gap: 0.35rem;
    align-items: center;
}
[data-testid="stElementContainer"]:has(.pg-nav-anchor) + [data-testid="stHorizontalBlock"] button[kind="primary"] {
    background-color: #2563eb !important;
    border-color: #2563eb !important;
    color: #ffffff !important;
    font-weight: 700 !important;
    border-radius: 10px !important;
    min-height: 2.35rem !important;
    padding: 0.25rem 0.6rem !important;
}
[data-testid="stElementContainer"]:has(.pg-nav-anchor) + [data-testid="stHorizontalBlock"] button[kind="secondary"] {
    background-color: #ffffff !important;
    border-color: #e2e8f0 !important;
    color: #334155 !important;
    font-weight: 500 !important;
    border-radius: 10px !important;
    min-height: 2.35rem !important;
    padding: 0.25rem 0.6rem !important;
}
[data-testid="stElementContainer"]:has(.pg-nav-anchor) + [data-testid="stHorizontalBlock"] button[kind="secondary"]:hover:not(:disabled) {
    border-color: #2563eb !important;
    color: #2563eb !important;
}
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def style_fig(fig, height=360, legend_top=True, hover_unified=False):
    fig.update_layout(
        height=height,
        template="plotly_white",
        font=dict(family="Inter, sans-serif", size=13, color="#334155"),
        title_font=dict(size=16, color="#0f172a", family="Inter, sans-serif"),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=14, r=14, t=54, b=20),
        hovermode="x unified" if hover_unified else "closest",
    )
    if legend_top:
        fig.update_layout(
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                title_text="",
            )
        )
    fig.update_xaxes(showgrid=False, linecolor="#cbd5e1")
    fig.update_yaxes(gridcolor="#f1f5f9", zerolinecolor="#cbd5e1")
    return fig


def query(sql, params=None):
    with duckdb.connect(str(P / "warehouse.duckdb"), read_only=True) as db:
        return db.execute(sql, params or []).fetchdf()


if not (P / "warehouse.duckdb").exists():
    st.info("Chưa có kết quả. Hãy chạy bước tạo kế hoạch và đồng bộ dữ liệu.")
    st.stop()

r = json.loads((P / "steps5_6_result.json").read_text(encoding="utf-8"))

with st.sidebar:
    st.markdown("## ⚙️ Điều khiển kịch bản")
    budget = st.number_input(
        "Ngân sách mỗi kỳ (GBP)",
        min_value=0.0,
        value=float(r["budget_gbp_per_week"]),
        step=1000.0,
    )
    occupied = int(r["occupied_including_inbound"])
    capacity = st.number_input(
        "Sức chứa tổng (đơn vị)",
        min_value=occupied,
        value=max(occupied, int(r["capacity_units"])),
        step=1000,
    )

base = query("select * from plan_candidates")
allocated = allocation(base.to_dict("records"), budget, capacity, occupied)
plan = pd.DataFrame(allocated)

with st.sidebar:
    st.divider()
    st.markdown("## 🔍 Bộ lọc dữ liệu")
    choices = sorted(plan.ABCXYZ.unique())
    selected = st.multiselect("Nhóm ABC–XYZ", choices, default=choices)
    search = st.text_input("Tìm mã SKU", placeholder="Nhập mã SKU (vd: 85123A)...")
    only = st.checkbox("Chỉ SKU được duyệt nhập")

view = plan[plan.ABCXYZ.isin(selected)]
if search:
    view = view[view.StockCode.str.contains(search, case=False, regex=False)]
if only:
    view = view[view.AllocatedQty > 0]

# Metrics calculation
approved_count = int((view.AllocatedQty > 0).sum())
total_catalog = len(plan)
total_qty = float(view.AllocatedQty.sum())
total_cost = float(view.OrderCostGBP.sum())
total_forecast = float(view.ForecastUnits.sum())
budget_used_pct = min(100.0, (total_cost / budget * 100)) if budget > 0 else 0.0
approved_pct = (approved_count / total_catalog * 100) if total_catalog > 0 else 0.0

# Sidebar live meters (rendered after allocation so it reflects current budget usage)
projected_occupied = occupied + int(plan.AllocatedQty.sum())
cap_used_pct = min(100.0, (projected_occupied / capacity * 100)) if capacity > 0 else 0.0
budget_all_pct = min(100.0, (float(plan.OrderCostGBP.sum()) / budget * 100)) if budget > 0 else 0.0

with st.sidebar:
    st.markdown(
        f"""
        <div class="meter-box">
            <div class="meter-row">
                <span>Ngân sách sử dụng</span>
                <strong>{budget_all_pct:.1f}%</strong>
            </div>
            <div class="meter-track">
                <div class="meter-fill {'warn' if budget_all_pct > 95 else ''}" style="width: {budget_all_pct:.1f}%"></div>
            </div>
            <div class="meter-row">
                <span>Sức chứa sau nhập</span>
                <strong>{projected_occupied:,} / {capacity:,}</strong>
            </div>
            <div class="meter-track" style="margin-bottom: 0;">
                <div class="meter-fill teal" style="width: {cap_used_pct:.1f}%"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Ràng buộc ngân sách & sức chứa được tính trên toàn danh mục trước khi áp dụng bộ lọc.")

# Compact Top Header
st.markdown(
    f"""
    <div class="top-bar">
        <div>
            <div class="top-bar-title">📦 Điều phối &amp; Bổ sung Tồn kho</div>
            <div class="top-bar-sub">HDFS / Spark → DuckDB → Streamlit · Kịch bản mô phỏng lịch sử</div>
        </div>
        <div class="pill-group">
            <span class="status-pill">🗓️ Kỳ: <strong>{r['forecast_week']}</strong></span>
            <span class="status-pill">🏷️ Danh mục: <strong>{r['modeled_skus']} SKU</strong></span>
            <span class="status-pill">🤖 Dự báo: <strong>{r['selected_forecast'].upper()}</strong></span>
        </div>
    </div>
    <div class="kpi-anchor"></div>
    """,
    unsafe_allow_html=True,
)

# 4 KPI Cards
k1, k2, k3, k4 = st.columns(4)
k1.metric(
    "SKU được duyệt",
    approved_count,
    delta=f"{approved_pct:.1f}% tổng danh mục",
    delta_color="off",
)
k2.metric(
    "Số lượng nhập",
    f"{total_qty:,.0f}",
    delta=f"Đề xuất: {view.SuggestedQty.sum():,.0f}",
    delta_color="off",
)
k3.metric(
    "Chi phí giả định",
    f"£{total_cost:,.0f}",
    delta=f"{budget_used_pct:.1f}% ngân sách",
    delta_color="off",
)
k4.metric(
    "Nhu cầu dự báo tuần",
    f"{total_forecast:,.0f}",
    delta=f"Đang hiển thị {len(view)} SKU",
    delta_color="off",
)

st.write("")

t1, t2, t3, t4 = st.tabs(
    [
        "📦 Kế hoạch nhập",
        "📈 Dự báo nhu cầu",
        "⚖️ Mô phỏng đối chứng",
        "🗄️ Dữ liệu & Giả định",
    ]
)

with t1:
    c_left, c_right = st.columns([1.35, 1])
    with c_left:
        chart = (
            view.groupby("ABCXYZ", as_index=False)[["SuggestedQty", "AllocatedQty"]]
            .sum()
            .melt(id_vars="ABCXYZ", var_name="Loại", value_name="Số lượng")
        )
        chart["Loại"] = chart["Loại"].replace(
            {"SuggestedQty": "Đề xuất", "AllocatedQty": "Được duyệt"}
        )
        fig_alloc = px.bar(
            chart,
            x="ABCXYZ",
            y="Số lượng",
            color="Loại",
            barmode="group",
            title="Lượng đề xuất và lượng được duyệt theo nhóm ABC–XYZ",
            color_discrete_sequence=["#cbd5e1", "#2563eb"],
        )
        fig_alloc.update_traces(marker_cornerradius=5)
        fig_alloc.update_xaxes(title="")
        st.plotly_chart(style_fig(fig_alloc, height=340), use_container_width=True)

    with c_right:
        cost_grp = (
            view.groupby("ABCXYZ", as_index=False)["OrderCostGBP"]
            .sum()
            .sort_values("OrderCostGBP", ascending=True)
        )
        fig_cost = px.bar(
            cost_grp,
            x="OrderCostGBP",
            y="ABCXYZ",
            orientation="h",
            title="Phân bổ chi phí nhập theo nhóm (GBP)",
            color="OrderCostGBP",
            color_continuous_scale="Blues",
        )
        fig_cost.update_traces(marker_cornerradius=5)
        fig_cost.update_layout(coloraxis_showscale=False)
        fig_cost.update_xaxes(title="Chi phí (GBP)", tickprefix="£")
        fig_cost.update_yaxes(title="")
        st.plotly_chart(style_fig(fig_cost, height=340, legend_top=False), use_container_width=True)

    # Table toolbar
    hdr_col, status_col, dl_col = st.columns([1.3, 1.5, 0.9])
    with hdr_col:
        st.subheader("Danh sách phân bổ chi tiết")
    with status_col:
        quick_status = st.radio(
            "Trạng thái",
            ["Tất cả", "Được duyệt", "Cần nhập nhưng chưa duyệt"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with dl_col:
        st.download_button(
            "⬇️ Xuất CSV",
            view.to_csv(index=False).encode("utf-8-sig"),
            "ke_hoach_nhap.csv",
            "text/csv",
            use_container_width=True,
        )

    table_view = view
    if quick_status == "Được duyệt":
        table_view = view[view.AllocatedQty > 0]
    elif quick_status == "Cần nhập nhưng chưa duyệt":
        table_view = view[(view.SuggestedQty > 0) & (view.AllocatedQty == 0)]

    cols = [
        "StockCode",
        "ABCXYZ",
        "OnHand",
        "OnOrder",
        "ForecastUnits",
        "ReviewWeeks",
        "DaysUntilReview",
        "DaysToSafety",
        "ROP",
        "SafetyStock",
        "SuggestedQty",
        "AllocatedQty",
        "OrderCostGBP",
        "PriorityScore",
        "Reason",
        "AllocationReason",
    ]
    if table_view.empty:
        st.info("Không có SKU nào khớp với bộ lọc hiện tại.")
    else:
        import math

        total_rows = len(table_view)
        if "plan_page" not in st.session_state:
            st.session_state.plan_page = 1

        page_size = 10
        total_pages = max(1, math.ceil(total_rows / page_size))
        if st.session_state.plan_page > total_pages:
            st.session_state.plan_page = total_pages
        if st.session_state.plan_page < 1:
            st.session_state.plan_page = 1

        cur_page = st.session_state.plan_page
        start_idx = (cur_page - 1) * page_size
        end_idx = min(start_idx + page_size, total_rows)

        if total_pages <= 6:
            items = list(range(1, total_pages + 1))
        elif cur_page <= 2:
            items = [1, 2, 3, "...", total_pages]
        elif cur_page == 3:
            items = [1, 2, 3, 4, "...", total_pages]
        elif cur_page >= total_pages - 1:
            items = [1, "...", total_pages - 2, total_pages - 1, total_pages]
        elif cur_page == total_pages - 2:
            items = [1, "...", total_pages - 3, total_pages - 2, total_pages - 1, total_pages]
        else:
            items = [1, "...", cur_page - 1, cur_page, cur_page + 1, "...", total_pages]

        disp = table_view[cols].sort_values("PriorityScore", ascending=False).iloc[start_idx:end_idx].copy()
        disp = disp.rename(
            columns={
                "StockCode": "Mã SKU",
                "ABCXYZ": "Nhóm",
                "OnHand": "Tồn kho",
                "OnOrder": "Đang về",
                "ForecastUnits": "Dự báo",
                "ReviewWeeks": "Chu kỳ (tuần)",
                "DaysUntilReview": "Ngày tới kỳ",
                "DaysToSafety": "Ngày chạm SS",
                "ROP": "ROP",
                "SafetyStock": "Tồn an toàn",
                "SuggestedQty": "Đề xuất",
                "AllocatedQty": "Duyệt nhập",
                "OrderCostGBP": "Chi phí (£)",
                "PriorityScore": "Điểm ưu tiên",
                "Reason": "Lý do đề xuất",
                "AllocationReason": "Kết quả phân bổ",
            }
        )
        for col in ["Tồn kho", "Đang về", "Chu kỳ (tuần)", "Đề xuất", "Duyệt nhập"]:
            disp[col] = disp[col].map(lambda x: f"{int(x):,}" if pd.notna(x) else "")
        for col in ["Dự báo", "Ngày tới kỳ", "Ngày chạm SS", "ROP", "Tồn an toàn"]:
            disp[col] = disp[col].map(lambda x: f"{x:,.1f}" if pd.notna(x) else "")
        disp["Chi phí (£)"] = disp["Chi phí (£)"].map(lambda x: f"£{x:,.2f}" if pd.notna(x) else "")
        disp["Điểm ưu tiên"] = disp["Điểm ưu tiên"].map(lambda x: f"{x:.2f}" if pd.notna(x) else "")
        html_tbl = disp.to_html(index=False, escape=True)
        st.markdown(f'<div class="styled-table-wrap">{html_tbl}</div>', unsafe_allow_html=True)

        st.markdown('<div class="pg-nav-anchor"></div>', unsafe_allow_html=True)
        left_col, spacer_col, right_col = st.columns([1.8, 1.0, 2.2])
        with left_col:
            st.markdown(
                f"<div style='padding-top: 0.35rem; color: #475569; font-size: 0.96rem;'>"
                f"Hiển thị <strong>{start_idx + 1} – {end_idx}</strong> trên tổng số <strong>{total_rows}</strong> SKU</div>",
                unsafe_allow_html=True,
            )
        with right_col:
            col_weights = [1.5] + [0.45 if it == "..." else 0.85 for it in items] + [1.4]
            nav_cols = st.columns(col_weights)
            with nav_cols[0]:
                if st.button("‹ Trước", key="pg_prev", use_container_width=True, disabled=cur_page <= 1):
                    st.session_state.plan_page -= 1
                    st.rerun()
            for idx, item in enumerate(items, start=1):
                with nav_cols[idx]:
                    if item == "...":
                        st.markdown(
                            "<div style='text-align: center; padding-top: 0.35rem; color: #64748b; font-weight: 600;'>...</div>",
                            unsafe_allow_html=True,
                        )
                    else:
                        if st.button(
                            str(item),
                            key=f"pg_num_{item}",
                            type="primary" if item == cur_page else "secondary",
                            use_container_width=True,
                        ):
                            st.session_state.plan_page = item
                            st.rerun()
            with nav_cols[-1]:
                if st.button("Sau ›", key="pg_next", use_container_width=True, disabled=cur_page >= total_pages):
                    st.session_state.plan_page += 1
                    st.rerun()
    st.caption(
        "DaysUntilReview: số ngày tới kỳ kiểm tra · DaysToSafety: ước lượng ngày chạm tồn an toàn (trống nếu dự báo = 0) · Lead time giả định 7 ngày."
    )

with t2:
    sku_list = sorted(plan.StockCode)
    sel_col, info_col = st.columns([1, 2.3])
    with sel_col:
        sku = st.selectbox("Chọn mã SKU xem lịch sử & dự báo", sku_list)

    sku_row = plan[plan.StockCode == sku].iloc[0]
    with info_col:
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Nhóm", str(sku_row["ABCXYZ"]))
        s2.metric("Tồn hiện tại", f"{int(sku_row['OnHand']):,}")
        s3.metric("Dự báo tuần tới", f"{sku_row['ForecastUnits']:,.1f}")
        s4.metric("Duyệt nhập", f"{int(sku_row['AllocatedQty']):,}")

    pred = query("select * from predictions where StockCode=? order by Week", [sku])
    series_labels = {
        "OriginalSales": "Bán gốc",
        "Demand": "Nhu cầu (P99)",
        "Baseline": "TB trượt 4 tuần",
        "RF": "Mô hình RF",
    }
    if r.get("version") == "upgrade_v2":
        up = query('select Week, Prediction as Upgraded from forecast_upgrade where StockCode=? and Horizon=1 order by Week', [sku])
        pred = pred.merge(up, on="Week", how="left")
        series_labels["Upgraded"] = "Dự báo nâng cấp v2"
        series_labels["RF"] = "RF bản cũ (P99)"
    melted = pred.melt(
        id_vars=["Week"],
        value_vars=list(series_labels.keys()),
        var_name="Chuỗi",
        value_name="Số lượng",
    )
    melted["Chuỗi"] = melted["Chuỗi"].map(series_labels)
    fig_pred = px.line(
        melted,
        x="Week",
        y="Số lượng",
        color="Chuỗi",
        labels={"Week": "Tuần"},
        title=f"Diễn biến bán thực tế và dự báo – SKU {sku}",
        color_discrete_map={
            "Bán gốc": "#94a3b8",
            "Nhu cầu (P99)": "#0f172a",
            "TB trượt 4 tuần": "#0d9488",
            "Mô hình RF": "#2563eb",
        },
    )
    fig_pred.update_traces(line=dict(width=2.3))
    fig_pred.update_traces(selector=dict(name="Bán gốc"), line=dict(dash="dot", width=1.6))
    fig_pred.update_xaxes(title="Tuần", tickformat="%m/%Y")
    st.plotly_chart(style_fig(fig_pred, height=400, hover_unified=True), use_container_width=True)
    selected_label = ("Chọn theo nhóm và chân trời – v2" if r.get("version") == "upgrade_v2" else
                      "TB trượt 4 tuần" if r["selected_forecast"].lower() == "baseline" else "Mô hình RF")
    st.caption(
        f"Bán gốc: lượng bán thực tế ban đầu · Nhu cầu (P99): lượng bán đã chặn ngoại lệ P99 · TB trượt 4 tuần: mô hình cơ sở (Baseline) · Mô hình RF: Random Forest. Mô hình chọn: **{selected_label}**."
    )

    st.subheader("So sánh độ chính xác mô hình (Tập Test)")
    scores = r.get("forecast_scores") or json.loads((P / "steps3_4_result.json").read_text(encoding="utf-8"))["scores"]["test"]
    if r.get("version") == "upgrade_v2":
        st.caption("Bảng dưới so cùng lượng bán gốc. Đường P99 và RF bản cũ chỉ giữ để đối chiếu. Kỳ test này đã được xem ở v1 nên kết quả v2 là đánh giá lại hồi cứu.")
    scores_df = pd.DataFrame(scores).T.reset_index().rename(columns={"index": "Mô hình"})
    scores_disp = pd.DataFrame(
        {
            "Mô hình": scores_df["Mô hình"],
            "WAPE (%)": (scores_df["wape"] * 100).map(lambda x: f"{x:.2f}%"),
            "RMSE": scores_df["rmse"].map(lambda x: f"{x:.2f}"),
            "Số dòng kiểm thử": scores_df["rows"].map(lambda x: f"{int(x):,}"),
        }
    )
    scores_html = scores_disp.to_html(index=False, escape=True)
    st.markdown(f'<div class="styled-table-wrap">{scores_html}</div>', unsafe_allow_html=True)

with t3:
    st.subheader("So sánh tổng thể hai chính sách")
    sim = r["simulation"]
    p_cols = st.columns(2)
    for idx, (pol_key, pol_label, card_cls, tag_txt) in enumerate(
        [
            ("baseline", "Chính sách Baseline", "baseline", "Chuẩn đối chứng"),
            ("proposed", "Chính sách Đề xuất (Proposed)", "proposed", "Tối ưu phân bổ"),
        ]
    ):
        d = sim[pol_key]
        with p_cols[idx]:
            st.markdown(
                f"""
                <div class="policy-card {card_cls}">
                    <div class="policy-header">
                        <span class="policy-name">{pol_label}</span>
                        <span class="policy-tag {'muted' if pol_key == 'baseline' else ''}">{tag_txt}</span>
                    </div>
                    <div class="policy-grid">
                        <div>
                            <div class="policy-stat-label">Tỷ lệ đáp ứng (Fill Rate)</div>
                            <div class="policy-stat-val">{d['fill_rate']*100:.2f}%</div>
                        </div>
                        <div>
                            <div class="policy-stat-label">Tỷ lệ thiếu hàng (Stockout)</div>
                            <div class="policy-stat-val">{d['stockout_rate']*100:.2f}%</div>
                        </div>
                        <div>
                            <div class="policy-stat-label">Đơn vị thất thoát</div>
                            <div class="policy-stat-val">{d['lost_units']:,.0f}</div>
                        </div>
                        <div>
                            <div class="policy-stat-label">Giá trị tồn TB / Tổng nhập</div>
                            <div class="policy-stat-val">£{d['average_inventory_value_gbp']:,.0f} / £{d['purchased_value_gbp']:,.0f}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.write("")
    policy_labels = {"baseline": "Đối chứng", "proposed": "Đề xuất"}
    weekly = query("select * from simulation_weekly order by Week,Policy")
    weekly["FillRate"] = weekly.Served / weekly.Demand
    weekly["Chính sách"] = weekly["Policy"].map(lambda p: policy_labels.get(p, p))

    w1, w2 = st.columns(2)
    with w1:
        fig_fill = px.line(
            weekly,
            x="Week",
            y="FillRate",
            color="Chính sách",
            labels={"Week": "Tuần", "FillRate": "Tỷ lệ đáp ứng"},
            title="Tỷ lệ đáp ứng theo tuần",
            color_discrete_map={"Đối chứng": "#64748b", "Đề xuất": "#2563eb"},
        )
        fig_fill.update_yaxes(tickformat=".0%", title="Tỷ lệ đáp ứng")
        fig_fill.update_xaxes(title="Tuần", tickformat="%m/%Y")
        fig_fill.update_traces(line=dict(width=2.4))
        st.plotly_chart(style_fig(fig_fill, height=350, hover_unified=True), use_container_width=True)

    with w2:
        fig_val = px.line(
            weekly,
            x="Week",
            y="InventoryValueGBP",
            color="Chính sách",
            labels={"Week": "Tuần", "InventoryValueGBP": "Giá trị tồn (GBP)"},
            title="Giá trị tồn cuối tuần (GBP)",
            color_discrete_map={"Đối chứng": "#64748b", "Đề xuất": "#0d9488"},
        )
        fig_val.update_yaxes(tickprefix="£", title="Giá trị tồn (GBP)")
        fig_val.update_xaxes(title="Tuần", tickformat="%m/%Y")
        fig_val.update_traces(line=dict(width=2.4))
        st.plotly_chart(style_fig(fig_val, height=350, hover_unified=True), use_container_width=True)

    checks = []
    for policy, result in sim.items():
        checks.extend(
            [
                {
                    "Policy": policy_labels.get(policy, policy),
                    **g,
                    "FillRatePct": g["FillRate"] * 100,
                    "TargetPct": g["Target"] * 100,
                    "Đạt mục tiêu": g["FillRate"] >= g["Target"],
                }
                for g in result["groups"]
            ]
        )
    checks_df = pd.DataFrame(checks)
    st.subheader("Mức phục vụ thực tế theo nhóm ABC–XYZ")
    g1, g2 = st.columns([1.2, 1])
    with g1:
        fig_grp = px.bar(
            checks_df,
            x="Group",
            y="FillRatePct",
            color="Policy",
            barmode="group",
            labels={"Policy": "Chính sách", "Group": "Nhóm", "FillRatePct": "Tỷ lệ đáp ứng (%)"},
            title="Tỷ lệ đáp ứng thực tế (%) theo từng nhóm",
            color_discrete_map={"Đối chứng": "#94a3b8", "Đề xuất": "#2563eb"},
        )
        fig_grp.update_traces(marker_cornerradius=5)
        fig_grp.update_yaxes(title="Tỷ lệ đáp ứng (%)", range=[0, 105])
        fig_grp.update_xaxes(title="Nhóm")
        st.plotly_chart(style_fig(fig_grp, height=350), use_container_width=True)
    with g2:
        def _status_badge(ok: bool) -> str:
            if ok:
                return '<span style="display:inline-block;padding:2px 10px;border-radius:999px;background:#dcfce7;color:#15803d;font-weight:600;font-size:12.5px;">✓ Đạt</span>'
            return '<span style="display:inline-block;padding:2px 10px;border-radius:999px;background:#f1f5f9;color:#64748b;font-weight:600;font-size:12.5px;">Chưa đạt</span>'

        checks_disp = pd.DataFrame(
            {
                "Chính sách": checks_df["Policy"],
                "Nhóm": checks_df["Group"],
                "Thực tế": checks_df["FillRatePct"].map(lambda x: f"{x:.1f}%"),
                "Mục tiêu": checks_df["TargetPct"].map(lambda x: f"{x:.1f}%"),
                "Trạng thái": checks_df["Đạt mục tiêu"].map(_status_badge),
            }
        )
        checks_html = checks_disp.to_html(index=False, escape=False)
        st.markdown(
            f'<div class="styled-table-wrap" style="max-height: 350px; overflow-y: auto;">{checks_html}</div>',
            unsafe_allow_html=True,
        )
    st.caption(
        "So sánh hai chính sách trên cùng nhu cầu gốc, tồn đầu kỳ và nguồn lực. Mục tiêu phục vụ không được đảm bảo khi nguồn lực hoặc độ chính xác dự báo hạn chế."
    )

with t4:
    info_c1, info_c2 = st.columns([1, 1.35])
    with info_c1:
        assumptions_html = "".join(f"<li>{note}</li>" for note in r["assumptions"])
        st.markdown(
            f"""
            <div class="ui-card">
                <div class="ui-card-title">📋 Thông tin kiểm định &amp; Giả định mô hình</div>
                <p style="margin-bottom: 0.7rem; color: #334155;">
                    Giai đoạn kiểm định: <strong>{r['test_from']}</strong> → <strong>{r['test_to']}</strong>
                    ({r['weeks']} tuần cho mỗi chính sách).
                </p>
                <ul style="padding-left: 1.2rem; margin: 0; color: #334155;">
                    {assumptions_html}
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with info_c2:
        country = query("select * from countries order by SalesGBP desc limit 10").sort_values(
            "SalesGBP", ascending=True
        )
        fig_country = px.bar(
            country,
            x="SalesGBP",
            y="Country",
            orientation="h",
            title="Top 10 quốc gia có giá trị bán cao nhất (Dữ liệu Clean)",
            color="SalesGBP",
            color_continuous_scale="Teal",
        )
        fig_country.update_traces(marker_cornerradius=5)
        fig_country.update_layout(coloraxis_showscale=False)
        fig_country.update_xaxes(title="Doanh thu (GBP)", tickprefix="£")
        fig_country.update_yaxes(title="")
        st.plotly_chart(style_fig(fig_country, height=400, legend_top=False), use_container_width=True)

    st.caption(
        "Country là quốc gia khách hàng, không phải mã kho. Dashboard đọc trực tiếp DuckDB và tính phân bổ tại chỗ, không khởi động lại Spark khi lọc."
    )
    if (P / "upgrade/benchmark_summary.json").exists():
        bench = json.loads((P / "upgrade/benchmark_summary.json").read_text(encoding="utf-8"))
        st.subheader("Hiệu năng tổng hợp Spark trên dữ liệu nhân bản logic 10×")
        bench_df = pd.DataFrame(bench["table"]).rename(columns={"Workers": "Số worker", "LogicalRows": "Số dòng logic", "MedianSeconds": "Trung vị (giây)", "Speedup": "Speedup", "MinSeconds": "Nhanh nhất (giây)", "MaxSeconds": "Chậm nhất (giây)"})
        st.dataframe(bench_df, use_container_width=True, hide_index=True)
        st.caption("Ba lần chạy mỗi cấu hình sau làm nóng; cùng một máy vật lý. Chỉ đo tổng hợp ETL, chưa đo huấn luyện RF. Dữ liệu 10× được tạo trong query để đo hiệu năng, không dùng huấn luyện nghiệp vụ.")
