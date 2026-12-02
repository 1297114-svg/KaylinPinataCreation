import json
import math
from decimal import Decimal, ROUND_HALF_UP
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------
# Career Venture Lab - Stage 1 Dashboard
# Pathway: NUR-2 (Precalculus | Nurse-led health education simulation)
# Team ID: healthcare
# ---------------------------------------------------------

st.set_page_config(
    page_title="Career Venture Lab | Team healthcare (NUR-2)",
    page_icon="🩺",
    layout="wide",
)

def money(val) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def init_state():
    if "initialized" in st.session_state:
        return
    st.session_state.initialized = True
    st.session_state.team_id = "healthcare"
    st.session_state.course = "Precalculus"
    st.session_state.pathway_id = "NUR-2"
    st.session_state.selected_level = "Foundation"
    st.session_state.level_approved = False
    st.session_state.state_version = 1
    st.session_state.simulation_date = "2027-01-31"
    st.session_state.snapshot_id = "SNAP-HEALTHCARE-V1"

    # NUR Package Baseline Inputs (Handbook p. 83)
    st.session_state.owner_contribution = 6000.00
    st.session_state.equipment_assets = 1500.00
    st.session_state.pre_opening_expense = 500.00
    st.session_state.opening_cash = 4000.00
    st.session_state.current_cash = 4000.00

    st.session_state.base_price = 25.00
    st.session_state.requested_demand = 80
    st.session_state.staff_hours = 30.0
    st.session_state.hours_per_unit = 0.5
    st.session_state.venue_seats = 60
    st.session_state.no_show_rate = 0.00
    st.session_state.satisfaction_mean = 4.0

    # Per-unit variable costs ($5/unit total)
    st.session_state.var_educator = 2.00
    st.session_state.var_materials = 2.00
    st.session_state.var_cleaning = 1.00

    # Monthly fixed costs ($700/month total)
    st.session_state.fix_venue = 250.00
    st.session_state.fix_software = 100.00
    st.session_state.fix_accessibility = 200.00
    st.session_state.fix_insurance = 150.00

    # Ledger & duplicate-run protection
    st.session_state.ledger = []
    st.session_state.processed_run_ids = []

init_state()

def get_unit_variable_cost() -> float:
    return (
        st.session_state.var_educator
        + st.session_state.var_materials
        + st.session_state.var_cleaning
    )

def get_monthly_fixed_cost() -> float:
    return (
        st.session_state.fix_venue
        + st.session_state.fix_software
        + st.session_state.fix_accessibility
        + st.session_state.fix_insurance
    )

def run_nur_month(
    run_id: str,
    sim_date: str,
    requested: int,
    price: float,
    staff_hours: float,
    hours_per_unit: float,
    venue_seats: int,
    no_show_rate: float,
    ad_cost: float = 0.0,
    capacity_override: int | None = None,
    mode: str = "Normal Mode",
):
    if run_id in st.session_state.processed_run_ids:
        return False, f"Duplicate run_id '{run_id}' rejected. No duplicate transaction recorded."

    if capacity_override is not None:
        derived_cap = int(capacity_override)
    else:
        staff_cap = math.floor(staff_hours / hours_per_unit) if hours_per_unit > 0 else 0
        derived_cap = min(staff_cap, int(venue_seats))

    booked = min(int(requested), derived_cap)
    attended = math.floor(booked * (1.0 - float(no_show_rate)))
    sold = attended
    unserved = max(0, int(requested) - booked)

    v_cost = get_unit_variable_cost()
    f_cost = get_monthly_fixed_cost()

    revenue = float(money(price * sold))
    var_expense = float(money(v_cost * sold))
    fix_expense = float(money(f_cost))
    mkt_expense = float(money(ad_cost))
    total_expense = float(money(var_expense + fix_expense + mkt_expense))
    operating_profit = float(money(revenue - total_expense))

    opening_cash = st.session_state.current_cash
    closing_cash = float(money(opening_cash + operating_profit))

    record = {
        "run_id": run_id,
        "date": sim_date,
        "mode": mode,
        "state_version": st.session_state.state_version,
        "requested": int(requested),
        "capacity": derived_cap,
        "booked": booked,
        "attended_sold": sold,
        "unserved_demand": unserved,
        "unit_price": price,
        "revenue": revenue,
        "variable_expense": var_expense,
        "fixed_expense": fix_expense,
        "marketing_expense": mkt_expense,
        "total_expense": total_expense,
        "operating_profit": operating_profit,
        "opening_cash": opening_cash,
        "closing_cash": closing_cash,
    }

    st.session_state.ledger.append(record)
    st.session_state.processed_run_ids.append(run_id)
    st.session_state.current_cash = closing_cash
    st.session_state.simulation_date = sim_date
    st.session_state.state_version += 1
    st.session_state.snapshot_id = f"SNAP-{st.session_state.team_id.upper()}-V{st.session_state.state_version}"
    return True, f"Recorded {run_id} ({mode}). Advanced to state_version v{st.session_state.state_version}."

def build_snapshot_dict() -> dict:
    v_cost = get_unit_variable_cost()
    f_cost = get_monthly_fixed_cost()
    staff_cap = math.floor(st.session_state.staff_hours / st.session_state.hours_per_unit)
    capacity = min(staff_cap, st.session_state.venue_seats)
    return {
        "team_id": st.session_state.team_id,
        "course": st.session_state.course,
        "pathway_id": st.session_state.pathway_id,
        "snapshot_id": st.session_state.snapshot_id,
        "state_version": st.session_state.state_version,
        "simulation_date": st.session_state.simulation_date,
        "base_period": "monthly",
        "currency": "USD",
        "level_by_skill": {"Precalculus": st.session_state.selected_level},
        "offerings": [
            {
                "offering_id": "NUR-OFF-1",
                "name": "General wellness education workshop",
                "unit": "workshop seat",
                "price": st.session_state.base_price,
                "D0": st.session_state.requested_demand,
                "derived_capacity": capacity,
            }
        ],
        "funding": {
            "owner_contribution": st.session_state.owner_contribution,
            "equipment_assets": st.session_state.equipment_assets,
            "pre_opening_expense": st.session_state.pre_opening_expense,
            "opening_cash": st.session_state.opening_cash,
            "current_cash": st.session_state.current_cash,
        },
        "cost_lines": {
            "variable_per_unit": {
                "educator_delivery": st.session_state.var_educator,
                "materials": st.session_state.var_materials,
                "cleaning_consumables": st.session_state.var_cleaning,
                "total_variable_per_unit": v_cost,
            },
            "monthly_fixed": {
                "venue": st.session_state.fix_venue,
                "scheduling_software": st.session_state.fix_software,
                "accessibility_support": st.session_state.fix_accessibility,
                "admin_insurance_assumption": st.session_state.fix_insurance,
                "total_monthly_fixed": f_cost,
            },
        },
        "capacity_inputs": {
            "staff_hours": st.session_state.staff_hours,
            "hours_per_unit": st.session_state.hours_per_unit,
            "venue_seats": st.session_state.venue_seats,
            "no_show_rate": st.session_state.no_show_rate,
            "satisfaction_mean": st.session_state.satisfaction_mean,
        },
        "ledger": st.session_state.ledger,
        "processed_run_ids": st.session_state.processed_run_ids,
    }

# ---------------------------------------------------------
# Sidebar Navigation
# ---------------------------------------------------------
st.sidebar.title("🩺 Career Venture Lab")
st.sidebar.caption(
    f"**Team:** `{st.session_state.team_id}` | **Pathway:** `{st.session_state.pathway_id}`\n\n"
    f"**Course:** `{st.session_state.course}` | **State:** `v{st.session_state.state_version}`"
)

module = st.sidebar.radio(
    "Dashboard Modules",
    [
        "Overview",
        "Inputs and Funding",
        "Math Skills and Levels",
        "Operations",
        "Finance & Ledger",
        "Snapshot & AI Handoff",
    ],
)

st.sidebar.divider()
st.sidebar.info(
    "**Educational Simulation Only:** Models fictional general wellness workshops. "
    "No clinical diagnosis, treatment, or real patient data."
)

# ---------------------------------------------------------
# MODULE 1: OVERVIEW
# ---------------------------------------------------------
if module == "Overview":
    st.title("Nurse-Led Health Education Simulation (`NUR-2`)")
    st.markdown(
        "**Plain-English Summary:** Your team runs a fictional community health-education studio "
        "offering general wellness workshops. This dashboard tracks your startup cash, workshop seat "
        "capacity, Precalculus pricing/cost models, and approved monthly records."
    )

    staff_cap = math.floor(st.session_state.staff_hours / st.session_state.hours_per_unit)
    derived_cap = min(staff_cap, st.session_state.venue_seats)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Spendable Cash", f"${st.session_state.current_cash:,.2f}")
    c2.metric("Workshop Price / Seat", f"${st.session_state.base_price:,.2f}")
    c3.metric("Monthly Seat Capacity", f"{derived_cap} seats")
    c4.metric("Current State Version", f"v{st.session_state.state_version}")

    st.subheader("Stage 1 Build Status")
    st.table(
        pd.DataFrame(
            [
                {"Module": "Inputs and Funding", "Status": "Active (Stage 1)", "Plain-English Role": "Adjust startup capital, workshop prices, hours, and costs."},
                {"Module": "Math Skills and Levels", "Status": "Active (Stage 1)", "Plain-English Role": "Precalculus average-cost & composed-profit graphs and tables."},
                {"Module": "Operations", "Status": "Active (Stage 1)", "Plain-English Role": "Check educator hours, venue limits, no-shows, and lost demand."},
                {"Module": "Finance & Ledger", "Status": "Active (Stage 1)", "Plain-English Role": "Run monthly simulations, fixture tests, and cash/profit checks."},
                {"Module": "Snapshot & AI Handoff", "Status": "Active (Stage 1)", "Plain-English Role": "Save/load JSON state and validate AI specialist proposals."},
                {"Module": "Report Center / Marketing / Assessment", "Status": "Planned (Stages 2-3)", "Plain-English Role": "Unlocks after Stage 1 fixture and math checks pass."},
            ]
        )
    )

# ---------------------------------------------------------
# MODULE 2: INPUTS AND FUNDING
# ---------------------------------------------------------
elif module == "Inputs and Funding":
    st.title("Inputs and Funding")
    st.markdown(
        "**Where to find inputs:** Use this module to edit your starting capital, workshop ticket price, "
        "educator hours, venue seats, and monthly expenses. Changes here update your live parameters."
    )

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Startup Capital & Opening Balances")
        st.session_state.owner_contribution = st.number_input(
            "Owner Contribution ($)", min_value=0.0, value=float(st.session_state.owner_contribution), step=100.0
        )
        st.session_state.equipment_assets = st.number_input(
            "Demonstration & Accessibility Equipment ($)", min_value=0.0, value=float(st.session_state.equipment_assets), step=100.0
        )
        st.session_state.pre_opening_expense = st.number_input(
            "Pre-Opening Setup Expense ($)", min_value=0.0, value=float(st.session_state.pre_opening_expense), step=50.0
        )
        st.caption(
            f"Opening Spendable Cash = ${st.session_state.owner_contribution - st.session_state.equipment_assets - st.session_state.pre_opening_expense:,.2f} "
            "(Equipment and startup setup are separate from monthly operating expenses.)"
        )

        st.subheader("Workshop Pricing & Capacity Inputs")
        st.session_state.base_price = st.number_input(
            "Base Price per Workshop Seat ($)", min_value=1.0, value=float(st.session_state.base_price), step=1.0
        )
        st.session_state.requested_demand = st.number_input(
            "Baseline Requested Demand D0 (seats/month)", min_value=0, value=int(st.session_state.requested_demand), step=5
        )
        st.session_state.staff_hours = st.number_input(
            "Educator Productive Hours / Month", min_value=0.0, value=float(st.session_state.staff_hours), step=1.0
        )
        st.session_state.hours_per_unit = st.number_input(
            "Educator Hours per Seat", min_value=0.1, value=float(st.session_state.hours_per_unit), step=0.1
        )
        st.session_state.venue_seats = st.number_input(
            "Venue Seat Limit / Month", min_value=0, value=int(st.session_state.venue_seats), step=5
        )
        st.session_state.no_show_rate = st.slider(
            "No-Show Rate (0.00 to 1.00)", min_value=0.0, max_value=1.0, value=float(st.session_state.no_show_rate), step=0.05
        )

    with col2:
        st.subheader("Variable Costs (Per Attended Seat)")
        st.session_state.var_educator = st.number_input("Educator Delivery ($/seat)", min_value=0.0, value=float(st.session_state.var_educator), step=0.5)
        st.session_state.var_materials = st.number_input("Workshop Materials ($/seat)", min_value=0.0, value=float(st.session_state.var_materials), step=0.5)
        st.session_state.var_cleaning = st.number_input("Cleaning & Consumables ($/seat)", min_value=0.0, value=float(st.session_state.var_cleaning), step=0.5)
        st.info(f"**Total Variable Cost per Seat ($v$):** ${get_unit_variable_cost():,.2f}")

        st.subheader("Fixed Monthly Overhead Costs")
        st.session_state.fix_venue = st.number_input("Venue Rental ($/month)", min_value=0.0, value=float(st.session_state.fix_venue), step=25.0)
        st.session_state.fix_software = st.number_input("Scheduling Software ($/month)", min_value=0.0, value=float(st.session_state.fix_software), step=25.0)
        st.session_state.fix_accessibility = st.number_input("Translation & Accessibility Support ($/month)", min_value=0.0, value=float(st.session_state.fix_accessibility), step=25.0)
        st.session_state.fix_insurance = st.number_input("Admin & Insurance Assumption ($/month)", min_value=0.0, value=float(st.session_state.fix_insurance), step=25.0)
        st.info(f"**Total Monthly Fixed Cost ($F$):** ${get_monthly_fixed_cost():,.2f}")

# ---------------------------------------------------------
# MODULE 3: MATH SKILLS AND LEVELS (PRECALCULUS ADAPTER)
# ---------------------------------------------------------
elif module == "Math Skills and Levels":
    st.title("Math Skills & Challenge Level Panel (`Precalculus` | `NUR-2`)")
    st.markdown(
        "**Plain-English Summary:** Explore how workshop volume and ticket price affect your costs and profits "
        "using Precalculus rational functions, function composition, and seasonal models."
    )

    col_a, col_b = st.columns([2, 1])
    with col_a:
        chosen_level = st.selectbox(
            "Select Challenge Level (Requires Teacher Approval)",
            ["Foundation", "Applied", "Advanced"],
            index=["Foundation", "Applied", "Advanced"].index(st.session_state.selected_level),
        )
        st.session_state.selected_level = chosen_level
    with col_b:
        st.session_state.level_approved = st.checkbox(
            "Teacher Approved Selected Level", value=st.session_state.level_approved
        )

    p0 = float(st.session_state.base_price)
    D0 = int(st.session_state.requested_demand)
    v = get_unit_variable_cost()
    F = get_monthly_fixed_cost()
    staff_cap = math.floor(st.session_state.staff_hours / st.session_state.hours_per_unit)
    cap = min(staff_cap, int(st.session_state.venue_seats))

    if chosen_level == "Foundation":
        st.subheader("Foundation Mode: Average Cost Rational Function")
        st.latex(r"C(s) = F + v \cdot s \quad \text{and} \quad A(s) = \frac{C(s)}{s} = \frac{F}{s} + v \quad \text{for } 0 < s \le \text{capacity}")
        st.markdown(
            f"- **Variables & Units:** $s$ = attended workshop seats ($0 < s \\le {cap}$); "
            f"$C(s)$ = total monthly cost (USD); $A(s)$ = average cost per seat (USD/seat).\n"
            f"- **Asymptotes & Domain:** Vertical asymptote at $s = 0$ (undefined because you cannot divide fixed cost \\${F:,.2f} by 0 seats). "
            f"Horizontal asymptote at $y = {v:,.2f}$ (as seats grow, average cost approaches the \\${v:,.2f} variable cost per seat)."
        )

        s_vals = np.arange(1, max(2, cap + 1))
        c_vals = F + v * s_vals
        a_vals = c_vals / s_vals
        df_math = pd.DataFrame({"Seats (s)": s_vals, "Total Cost C(s) ($)": c_vals, "Average Cost A(s) ($/seat)": np.round(a_vals, 2)})

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df_math["Seats (s)"], y=df_math["Average Cost A(s) ($/seat)"], mode="lines+markers", name="Average Cost A(s)"))
        fig.add_hline(y=v, line_dash="dash", annotation_text=f"Horizontal Asymptote y = ${v:.2f}")
        fig.update_layout(title="Foundation: Average Cost per Attended Seat A(s)", xaxis_title="Attended Seats (s)", yaxis_title="USD per Seat ($)")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df_math, use_container_width=True)
        st.warning("**Interpretation Prompt:** What happens to $A(s)$ near $s = 0$, and what is $A(\\text{capacity})$ at your current capacity?")

    elif chosen_level == "Applied":
        st.subheader("Applied Mode: Composed Price-to-Demand-to-Profit Functions")
        slope = D0 / p0
        breakpoint_p = p0 * (2.0 - (cap / D0)) if D0 > 0 else 0.0
        st.latex(
            r"q(p) = \max\left(0,\, 2D_0 - \frac{D_0}{p_0}p\right), \quad "
            r"s(p) = \min(\text{capacity},\, q(p)), \quad "
            r"P(p) = p\cdot s(p) - (F + v\cdot s(p))"
        )
        st.markdown(
            f"- **Domain:** $0 \\le p \\le {2*p0:,.2f}$ USD per seat.\n"
            f"- **Capacity Breakpoint Price:** $p = {p0:,.2f} \\times (2 - {cap}/{D0}) = \\${breakpoint_p:,.2f}$. "
            "Below this price, demand exceeds your seat capacity; above it, price limits attendance."
        )

        p_grid = np.linspace(0, 2 * p0, 41)
        q_grid = np.maximum(0.0, 2 * D0 - slope * p_grid)
        s_grid = np.minimum(float(cap), q_grid)
        rev_grid = p_grid * s_grid
        cost_grid = F + v * s_grid
        prof_grid = rev_grid - cost_grid

        df_app = pd.DataFrame({
            "Price p ($)": np.round(p_grid, 2),
            "Continuous Demand q(p)": np.round(q_grid, 2),
            "Constrained Seats s(p)": np.round(s_grid, 2),
            "Revenue R(p) ($)": np.round(rev_grid, 2),
            "Cost C(s(p)) ($)": np.round(cost_grid, 2),
            "Continuous Profit P(p) ($)": np.round(prof_grid, 2),
        })

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df_app["Price p ($)"], y=df_app["Revenue R(p) ($)"], mode="lines", name="Revenue R(p)"))
        fig.add_trace(go.Scatter(x=df_app["Price p ($)"], y=df_app["Cost C(s(p)) ($)"], mode="lines", name="Cost C(s(p))"))
        fig.add_trace(go.Scatter(x=df_app["Price p ($)"], y=df_app["Continuous Profit P(p) ($)"], mode="lines", name="Profit P(p)"))
        fig.add_hline(y=0, line_dash="dot", annotation_text="Break-Even ($0)")
        fig.update_layout(title="Applied: Composed Revenue, Cost & Profit vs. Ticket Price (Continuous Projection)", xaxis_title="Price per Seat ($)", yaxis_title="USD ($)")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df_app, use_container_width=True)
        st.info("Note: Graphs show continuous mathematical projections; actual ledger runs round completed seats to whole integers.")

    else:
        st.subheader("Advanced Mode: Fictional Seasonal Trigonometric Demand Model")
        st.latex(r"D(t) = D_0 \left(1 + 0.20 \sin\left(\frac{2\pi(t - 1)}{12}\right)\right), \quad s(t) = \min(\text{capacity},\, D(t))")
        st.markdown(
            "- **Model Assumptions:** $t$ = month index ($1$ to $12$), period = $12$ months, seasonal peak at $t = 4$ ($1.20 D_0$), "
            "seasonal trough at $t = 10$ ($0.80 D_0$). Assumed seasonality only—not real-world clinical data."
        )
        t_vals = np.arange(1, 13)
        d_t = D0 * (1.0 + 0.20 * np.sin(2 * np.pi * (t_vals - 1) / 12.0))
        s_t = np.minimum(float(cap), d_t)
        df_adv = pd.DataFrame({
            "Month Index (t)": t_vals,
            "Seasonal Demand D(t)": np.round(d_t, 2),
            "Capacity Limit": cap,
            "Realized Continuous Sales s(t)": np.round(s_t, 2),
        })

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=t_vals, y=d_t, mode="lines+markers", name="Seasonal Demand D(t)"))
        fig.add_trace(go.Scatter(x=t_vals, y=s_t, mode="lines+markers", name="Clipped Sales s(t)"))
        fig.add_hline(y=cap, line_dash="dash", annotation_text=f"Capacity ({cap} seats)")
        fig.update_layout(title="Advanced: 12-Month Seasonal Demand vs. Capacity Clipping", xaxis_title="Month (t)", yaxis_title="Workshop Seats")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df_adv, use_container_width=True)

# ---------------------------------------------------------
# MODULE 4: OPERATIONS
# ---------------------------------------------------------
elif module == "Operations":
    st.title("Operations & Capacity Planner")
    st.markdown(
        "**Plain-English Summary:** Checks whether educator hours or venue size is your bottleneck, "
        "applies your no-show rate, and calculates how many seats are actually attended vs. turned away."
    )

    staff_cap = math.floor(st.session_state.staff_hours / st.session_state.hours_per_unit)
    derived_cap = min(staff_cap, int(st.session_state.venue_seats))
    booked = min(int(st.session_state.requested_demand), derived_cap)
    attended = math.floor(booked * (1.0 - float(st.session_state.no_show_rate)))
    unserved = max(0, int(st.session_state.requested_demand) - booked)
    no_shows = booked - attended

    bottleneck = "Educator Hours" if staff_cap < st.session_state.venue_seats else (
        "Venue Seats" if st.session_state.venue_seats < staff_cap else "Balanced (Educator Hours = Venue Seats)"
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Requested Demand", f"{st.session_state.requested_demand} seats")
    c2.metric("Booked Seats", f"{booked} seats")
    c3.metric("Attended / Paid Seats", f"{attended} seats")
    c4.metric("Unserved Demand", f"{unserved} seats")

    st.info(
        f"**Active Bottleneck:** {bottleneck} (Educator capacity = {staff_cap} seats; Venue capacity = {st.session_state.venue_seats} seats). "
        f"No-shows this month = {no_shows} seats (payment and per-seat costs apply only to attended seats)."
    )

# ---------------------------------------------------------
# MODULE 5: FINANCE & LEDGER (WITH FIXTURE TESTS)
# ---------------------------------------------------------
elif module == "Finance & Ledger":
    st.title("Finance, Dated Ledger & Official NUR Acceptance Tests")
    st.markdown(
        "**Plain-English Summary:** Advance one monthly simulation step in Normal Mode, or run the Student Handbook's "
        "official **3-Month Fixture Test** and **20% No-Show Test** to verify your math."
    )

    tab_normal, tab_tests = st.tabs(["Normal Simulation Run", "Handbook Fixture & Acceptance Tests"])

    with tab_normal:
        with st.form("normal_run_form"):
            run_id = st.text_input("Unique Run ID", value=f"RUN-{st.session_state.state_version:03d}")
            sim_date = st.text_input("Simulation Month-End Date (YYYY-MM-DD)", value="2027-01-31")
            ad_cost = st.number_input("Approved Monthly Marketing Cost ($)", min_value=0.0, value=0.0, step=25.0)
            submitted = st.form_submit_button("Approve & Advance One Month (Normal Mode)")
            if submitted:
                ok, msg = run_nur_month(
                    run_id=run_id,
                    sim_date=sim_date,
                    requested=st.session_state.requested_demand,
                    price=st.session_state.base_price,
                    staff_hours=st.session_state.staff_hours,
                    hours_per_unit=st.session_state.hours_per_unit,
                    venue_seats=st.session_state.venue_seats,
                    no_show_rate=st.session_state.no_show_rate,
                    ad_cost=ad_cost,
                    capacity_override=None,
                    mode="Normal Mode",
                )
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

    with tab_tests:
        st.warning(
            "**Fixture-Test Mode Warning:** Replaying `monthly_fixture.csv` temporarily overrides capacity "
            "with supplied fixture numbers (60, 60, 45) to verify ledger math. Never mix Fixture Mode with Normal Mode."
        )
        col_t1, col_t2 = st.columns(2)
        with col_t1:
            if st.button("Reset & Run Official 3-Month NUR Fixture (p. 85)"):
                st.session_state.ledger = []
                st.session_state.processed_run_ids = []
                st.session_state.current_cash = 4000.00
                st.session_state.state_version = 1

                fixture_rows = [
                    ("FIX-2027-01", "2027-01-31", 80, 60, 0.0),
                    ("FIX-2027-02", "2027-02-28", 88, 60, 100.0),
                    ("FIX-2027-03", "2027-03-31", 72, 45, 0.0),
                ]
                for r_id, dt, req, cap_ov, ad in fixture_rows:
                    run_nur_month(
                        run_id=r_id,
                        sim_date=dt,
                        requested=req,
                        price=25.00,
                        staff_hours=30.0,
                        hours_per_unit=0.5,
                        venue_seats=60,
                        no_show_rate=0.0,
                        ad_cost=ad,
                        capacity_override=cap_ov,
                        mode="Fixture-Test Mode",
                    )
                st.success(
                    "Fixture completed! Expected Closing Cash: Jan = $4,500 | Feb = $4,900 | Mar = $5,100."
                )

        with col_t2:
            if st.button("Reset & Run 20% No-Show Test (p. 85)"):
                st.session_state.ledger = []
                st.session_state.processed_run_ids = []
                st.session_state.current_cash = 4000.00
                st.session_state.state_version = 1
                run_nur_month(
                    run_id="TEST-NOSHOW-20",
                    sim_date="2027-01-31",
                    requested=80,
                    price=25.00,
                    staff_hours=30.0,
                    hours_per_unit=0.5,
                    venue_seats=60,
                    no_show_rate=0.20,
                    ad_cost=0.0,
                    capacity_override=None,
                    mode="Business-Specific Test",
                )
                st.success(
                    "No-Show Test completed! Expected: Booked=60, Attended=48, Revenue=$1,200, Variable=$240, Profit=$260."
                )

    st.subheader("Approved Dated Transaction Ledger")
    if st.session_state.ledger:
        df_ledger = pd.DataFrame(st.session_state.ledger)
        st.dataframe(df_ledger, use_container_width=True)
        st.download_button(
            "Download Ledger CSV",
            data=df_ledger.to_csv(index=False),
            file_name=f"{st.session_state.team_id}_ledger_v{st.session_state.state_version}.csv",
            mime="text/csv",
        )
    else:
        st.caption("No simulation months recorded yet. Run a month above to populate the ledger.")

# ---------------------------------------------------------
# MODULE 6: SNAPSHOT & AI HANDOFF
# ---------------------------------------------------------
elif module == "Snapshot & AI Handoff":
    st.title("Snapshot Export & AI Recommendation Validation")
    st.markdown(
        "**Plain-English Summary:** Download your current business snapshot as a JSON file to attach to your "
        "Finance, Operations, Market/Marketing, and Reviewer Gems/Skills. When an AI specialist returns a "
        "recommendation, validate its `team_id` and `state_version` here before approving."
    )

    snap_dict = build_snapshot_dict()
    snap_json = json.dumps(snap_dict, indent=2)

    st.download_button(
        label=f"Export Current Snapshot JSON ({st.session_state.snapshot_id})",
        data=snap_json,
        file_name=f"{st.session_state.snapshot_id}.json",
        mime="application/json",
    )

    st.subheader("Restore Saved Snapshot JSON")
    uploaded_snap = st.file_uploader("Upload a previously saved snapshot JSON", type=["json"])
    if uploaded_snap is not None:
        try:
            loaded = json.load(uploaded_snap)
            if loaded.get("team_id") != st.session_state.team_id:
                st.error(f"Rejected: Snapshot team_id '{loaded.get('team_id')}' does not match '{st.session_state.team_id}'.")
            else:
                st.session_state.state_version = loaded["state_version"]
                st.session_state.snapshot_id = loaded["snapshot_id"]
                st.session_state.simulation_date = loaded["simulation_date"]
                st.session_state.current_cash = loaded["funding"]["current_cash"]
                st.session_state.ledger = loaded.get("ledger", [])
                st.session_state.processed_run_ids = loaded.get("processed_run_ids", [])
                st.success(f"Restored {st.session_state.snapshot_id} (v{st.session_state.state_version})!")
        except Exception as exc:
            st.error(f"Invalid snapshot file: {exc}")

    st.subheader("Validate AI Specialist Recommendation (Stale-Version Guard)")
    rec_text = st.text_area(
        "Paste JSON recommendation from Finance, Operations, Marketing, or Reviewer AI:",
        height=160,
        placeholder='{"role": "Finance", "team_id": "healthcare", "state_version": 1, "approval_status": "pending", "recommendation": "..."}',
    )
    if st.button("Validate AI Recommendation"):
        try:
            rec = json.loads(rec_text)
            if rec.get("team_id") != st.session_state.team_id:
                st.error(f"REJECTED: Wrong team_id ('{rec.get('team_id')}'). Expected '{st.session_state.team_id}'.")
            elif rec.get("state_version") != st.session_state.state_version:
                st.error(
                    f"REJECTED (Stale Version): Recommendation is for v{rec.get('state_version')}, "
                    f"but current simulation is v{st.session_state.state_version}."
                )
            else:
                st.success(
                    f"VALIDATED for v{st.session_state.state_version} ({rec.get('role', 'Specialist')}). "
                    "Status remains 'pending' until a student independently checks the math and approves."
                )
        except Exception as exc:
            st.error(f"Could not parse JSON recommendation: {exc}")
