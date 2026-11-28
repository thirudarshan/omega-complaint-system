import streamlit as st
import pandas as pd
import re
import os
import hmac
from classifier import ComplaintClassifier
from database import init_db, add_complaint, get_all_complaints, get_complaint, update_status

st.set_page_config(page_title="OMEGA | Smart Campus", page_icon="🎓", layout="wide", initial_sidebar_state="expanded")

init_db()

@st.cache_resource
def load_classifier():
    return ComplaintClassifier()

model = load_classifier()

# Visual theme: dark navy sidebar, bright campus-blue accents, soft neutral workspace.
st.markdown("""
<style>
:root { --navy:#101b36; --blue:#4169e1; --cyan:#22b8cf; --ink:#17233d; --muted:#71809a; }
.stApp { background: linear-gradient(135deg,#f5f8ff 0%,#f8faff 55%,#eef4ff 100%); color:var(--ink); }
[data-testid="stHeader"] { background:rgba(255,255,255,.78); }
.block-container { max-width: 1200px; padding-top: 1.7rem; padding-bottom: 3rem; }
section[data-testid="stSidebar"] { background:linear-gradient(180deg,#101b36 0%,#18294d 100%); }
section[data-testid="stSidebar"] * { color:#eef4ff !important; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label { background:rgba(255,255,255,.07); border:1px solid rgba(255,255,255,.08); border-radius:12px; padding:9px 12px; margin:4px 0; }
section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover { background:rgba(255,255,255,.15); }
.hero { background:linear-gradient(115deg,#14264b 0%,#244b91 62%,#287d9b 100%); padding:28px 32px; border-radius:22px; color:white; margin:0 0 26px 0; box-shadow:0 12px 30px rgba(26,58,112,.16); }
.hero h1 { color:white; font-size:2.2rem; margin:0 0 6px 0; font-weight:800; }
.hero p { color:#dce9ff; margin:0; font-size:1rem; }
.eyebrow { color:#9edcf1; text-transform:uppercase; letter-spacing:2px; font-size:.72rem; font-weight:800; margin-bottom:8px; }
.section-title { font-size:1.35rem; font-weight:800; color:#17294b; margin:8px 0 4px 0; }
.section-sub { color:#71809a; margin-bottom:18px; }
div[data-testid="stMetric"] { background:white; border:1px solid #e5ebf5; padding:17px 18px; border-radius:16px; box-shadow:0 5px 18px rgba(28,54,96,.05); }
div[data-testid="stMetricLabel"] { color:#71809a; font-weight:650; }
div[data-testid="stMetricValue"] { color:#17294b; font-weight:800; }
div[data-testid="stForm"] { background:white; border:1px solid #e5ebf5; border-radius:18px; padding:22px; box-shadow:0 8px 24px rgba(28,54,96,.05); }
 .stTextInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] > div { border-radius:10px; }
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    color:#17233d !important;
    -webkit-text-fill-color:#17233d !important;
    background-color:#ffffff !important;
    caret-color:#17233d !important;
    opacity:1 !important;
}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
    color:#7b8799 !important;
    -webkit-text-fill-color:#7b8799 !important;
    opacity:1 !important;
}
.stButton button, .stFormSubmitButton button { border-radius:10px; font-weight:750; padding:.58rem 1rem; }
div[data-testid="stAlert"] { border-radius:12px; }
.footer { color:#8793a8; text-align:center; font-size:.82rem; padding:22px 0 0 0; }
.small-card { background:white; border:1px solid #e5ebf5; border-radius:16px; padding:18px 20px; box-shadow:0 5px 18px rgba(28,54,96,.04); }
@media (max-width: 700px) { .hero { padding:22px; } .hero h1 {font-size:1.7rem;} }
</style>
""", unsafe_allow_html=True)

# -------------------------------------------------------------------
# Login configuration
# Demo credentials are used when Streamlit secrets are not configured.
# For deployment, define [auth.admin] and [auth.student] in .streamlit/secrets.toml.
# -------------------------------------------------------------------
DEMO_USERS = {
    "admin": {
        "email": "admin@gmail.com",
        "password": "Admin@123",
    },
    "student": {
        "email": "student@gmail.com",
        "password": "Student@123",
    },
}

def get_login_users():
    try:
        auth_settings = st.secrets.get("auth", {})
        configured_users = {}
        for role in ("admin", "student"):
            role_settings = auth_settings.get(role, {})
            configured_users[role] = {
                "email": role_settings.get("email", DEMO_USERS[role]["email"]),
                "password": role_settings.get("password", DEMO_USERS[role]["password"]),
            }
        return configured_users
    except Exception:
        return DEMO_USERS

LOGIN_USERS = get_login_users()

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "user_role" not in st.session_state:
    st.session_state.user_role = ""
if "user_email" not in st.session_state:
    st.session_state.user_email = ""

if not st.session_state.authenticated:
    st.markdown("""
    <div class="hero">
      <div class="eyebrow">TEAM OMEGA · CAMPUS SUPPORT</div>
      <h1>Welcome to Smart Campus</h1>
      <p>Sign in to access the student complaint management portal</p>
    </div>
    """, unsafe_allow_html=True)

    login_col, _ = st.columns([1, 1])
    with login_col:
        with st.container(border=True):
            st.markdown("### 🔐 Secure Login")
            login_role = st.radio(
                "Choose login type",
                ["Student", "Admin"],
                horizontal=True,
            )
            with st.form("login_form"):
                login_email = st.text_input(
                    "Email address or username",
                    placeholder="Student: enter email · Admin: enter email or admin",
                )
                login_password = st.text_input("Password", type="password", placeholder="Enter your password")
                login_submit = st.form_submit_button("Login", type="primary", use_container_width=True)

            if login_submit:
                role_key = login_role.lower()
                account = LOGIN_USERS[role_key]
                login_identifier = login_email.strip().lower()
                email_matches = hmac.compare_digest(
                    login_identifier, account["email"].strip().lower()
                )
                # Admin can sign in with either the email address or the username "admin".
                username_matches = (
                    role_key == "admin"
                    and hmac.compare_digest(login_identifier, "admin")
                )
                password_matches = hmac.compare_digest(
                    login_password, account["password"]
                )
                if (email_matches or username_matches) and password_matches:
                    st.session_state.authenticated = True
                    st.session_state.user_role = role_key
                    st.session_state.user_email = login_email.strip().lower()
                    st.rerun()
                else:
                    st.error("Invalid email or password. Please try again.")

            st.caption("Demo accounts are listed below. Change them before public use.")
            st.code(
                "Admin: admin or admin@gmail.com / Admin@123\\n"
                "Student: student@gmail.com / Student@123"
            )
    st.stop()

st.sidebar.markdown("""
<div style='padding:12px 4px 22px 4px;'>
  <div style='font-size:2rem;'>🎓</div>
  <div style='font-size:1.35rem;font-weight:850;letter-spacing:.3px;'>OMEGA</div>
  <div style='font-size:.78rem;color:#b9c9e8 !important;'>SMART CAMPUS PORTAL</div>
</div>
""", unsafe_allow_html=True)
st.sidebar.markdown(
    f"<div style='font-size:.82rem;color:#d8e5ff !important;margin-bottom:12px;'>"
    f"Signed in as <b>{st.session_state.user_email}</b><br>"
    f"Role: {st.session_state.user_role.title()}</div>",
    unsafe_allow_html=True,
)
if st.sidebar.button("Logout", use_container_width=True):
    st.session_state.authenticated = False
    st.session_state.user_role = ""
    st.session_state.user_email = ""
    st.rerun()

st.sidebar.markdown("<div style='font-size:.72rem;letter-spacing:1.5px;color:#9eb4dc !important;font-weight:800;margin:8px 0;'>MAIN MENU</div>", unsafe_allow_html=True)
if st.session_state.user_role == "admin":
    page = st.sidebar.radio("Navigate", ["Admin Dashboard"], label_visibility="collapsed")
else:
    page = st.sidebar.radio("Navigate", ["Submit Complaint", "Track Complaint"], label_visibility="collapsed")
st.sidebar.markdown("<div style='margin-top:28px;padding:14px;border-radius:13px;background:rgba(255,255,255,.09);font-size:.82rem;color:#d8e5ff !important;'>🔒 Secure access<br><span style='color:#b9c9e8 !important;'>Complaint records are stored locally in SQLite.</span></div>", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div class="eyebrow">TEAM OMEGA · CAMPUS SUPPORT</div>
  <h1>Smart Campus</h1>
  <p>AI-powered student complaint classification and resolution portal</p>
</div>
""", unsafe_allow_html=True)

if page == "Submit Complaint":
    st.markdown('<div class="section-title">📝 Raise a concern</div><div class="section-sub">Tell us what happened. Our AI will suggest a category and priority for your complaint.</div>', unsafe_allow_html=True)
    with st.form("complaint_form", clear_on_submit=True):
        left, right = st.columns(2)
        with left:
            name = st.text_input("Student name *", placeholder="Enter your full name")
            email_id = st.text_input(
                "Email ID *",
                value=st.session_state.user_email,
                key="student_contact_email",
                help="You can edit this email address. We will attach it to your complaint.",
                placeholder="Enter an email address where the campus team can contact you",
            )
            department = st.selectbox("Department", ["Select", "CSE", "IT", "ECE", "EEE", "AIDS", "Mechanical", "Civil", "Arts & Science", "Other"])
        with right:
            location = st.text_input("Issue location", placeholder="e.g. Block A, Room 204, Hostel")
            st.markdown("<div style='color:#71809a;font-size:.85rem;padding-top:2px;'>Tip: Include the building, room or area so the campus team can locate the issue faster.</div>", unsafe_allow_html=True)
        complaint_text = st.text_area("Complaint description *", height=155, placeholder="Describe the issue clearly. Example: The projector in classroom 204 is not working since this morning.")
        submitted = st.form_submit_button("✨  Classify and submit complaint", type="primary", use_container_width=True)

    if submitted:
        if not name.strip() or not email_id.strip() or not complaint_text.strip():
            st.error("Please enter your name, email ID and complaint description.")
        elif not re.fullmatch(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", email_id.strip()):
            st.error("Please enter a valid email address.")
        elif len(complaint_text.strip()) < 8:
            st.error("Please provide a little more detail so the AI can classify the complaint.")
        else:
            category, confidence = model.predict(complaint_text)
            priority = model.predict_priority(complaint_text)
            ticket_id = add_complaint(
                name=name.strip(), student_id=email_id.strip(),
                department="" if department == "Select" else department,
                location=location.strip(), complaint=complaint_text.strip(),
                category=category, confidence=confidence, priority=priority
            )
            st.success("Your complaint has been submitted successfully!")
            st.markdown('<div class="section-title">Your complaint ticket</div>', unsafe_allow_html=True)
            c1, c2, c3 = st.columns(3)
            c1.metric("Ticket ID", ticket_id)
            c2.metric("AI category", category)
            c3.metric("Suggested priority", priority)
            st.info(f"Save **{ticket_id}** to track your complaint from the Track Complaint page.")
            st.caption(f"Model confidence: {confidence:.0%}. This is an estimate, not a guarantee of accuracy.")

elif page == "Track Complaint":
    st.markdown('<div class="section-title">🔎 Track your complaint</div><div class="section-sub">Enter the ticket ID you received after submitting your complaint.</div>', unsafe_allow_html=True)
    with st.container(border=True):
        ticket_id = st.text_input("Complaint ticket ID", placeholder="e.g. OMEGA-00001")
        check = st.button("Check complaint status", type="primary", use_container_width=True)
    if check:
        record = get_complaint(ticket_id.strip().upper())
        if record is None:
            st.error("No complaint found. Check the ticket ID and try again.")
        else:
            st.success("Complaint record found")
            x, y, z = st.columns(3)
            x.metric("Ticket", record["ticket_id"])
            y.metric("Category", record["category"])
            z.metric("Priority", record["priority"])
            with st.container(border=True):
                st.markdown(f"**Current status:**  `{record['status']}`")
                st.write(f"**Submitted:** {record['created_at']}")
                st.write(f"**Description:** {record['complaint']}")
                if record["admin_note"]:
                    st.info(f"Admin update: {record['admin_note']}")

elif page == "Admin Dashboard":
    st.markdown('<div class="section-title">📊 Admin dashboard</div><div class="section-sub">Review incoming complaints, monitor progress and update resolution status.</div>', unsafe_allow_html=True)
    # This page is only included in the navigation for authenticated admins.
    st.caption("Refresh this dashboard to load complaints submitted in another browser session.")
    if st.button("🔄 Refresh complaints", type="secondary", key="refresh_complaints"):
        st.rerun()

    records = get_all_complaints()
    df = pd.DataFrame(records)
    if df.empty:
        st.info("No complaints have been submitted yet. Submit a sample complaint first.")
    else:
        total = len(df)
        pending = int((df["status"] == "Pending").sum())
        progress = int((df["status"] == "In Progress").sum())
        resolved = int((df["status"] == "Resolved").sum())
        a, b, c, d = st.columns(4)
        a.metric("Total complaints", total, help="All submitted tickets")
        b.metric("Pending", pending)
        c.metric("In progress", progress)
        d.metric("Resolved", resolved)

        chart_col, summary_col = st.columns([1.35, 1])
        with chart_col:
            st.markdown('<div class="section-title">Complaints by category</div>', unsafe_allow_html=True)
            st.bar_chart(df["category"].value_counts(), use_container_width=True)
        with summary_col:
            st.markdown('<div class="section-title">Status overview</div>', unsafe_allow_html=True)
            status_counts = df["status"].value_counts().reindex(["Pending", "In Progress", "Resolved"], fill_value=0)
            st.bar_chart(status_counts, use_container_width=True)

        st.markdown('<div class="section-title">All complaints</div>', unsafe_allow_html=True)
        f1, f2 = st.columns(2)
        with f1:
            category_filter = st.selectbox("Filter by category", ["All"] + sorted(df["category"].dropna().unique().tolist()))
        with f2:
            status_filter = st.selectbox("Filter by status", ["All", "Pending", "In Progress", "Resolved"])
        filtered = df.copy()
        if category_filter != "All":
            filtered = filtered[filtered["category"] == category_filter]
        if status_filter != "All":
            filtered = filtered[filtered["status"] == status_filter]

        # Include the actual complaint text and the student's contact email in the overview.
        display_cols = [
            col for col in [
                "ticket_id", "student_name", "student_id", "department", "category",
                "priority", "status", "location", "complaint", "created_at"
            ] if col in filtered.columns
        ]
        display_df = filtered[display_cols].rename(columns={
            "ticket_id": "Ticket ID",
            "student_name": "Student name",
            "student_id": "Student email",
            "department": "Department",
            "category": "Category",
            "priority": "Priority",
            "status": "Status",
            "location": "Location",
            "complaint": "Complaint description",
            "created_at": "Submitted at",
        })
        column_config = {}
        if "Complaint description" in display_df.columns:
            column_config["Complaint description"] = st.column_config.TextColumn(
                "Complaint description", width="large", help="Full complaint text submitted by the student"
            )
        if "Student email" in display_df.columns:
            column_config["Student email"] = st.column_config.TextColumn(
                "Student email", width="medium"
            )
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config=column_config,
        )

        # A dedicated details panel makes the full complaint easy for admins to read.
        if not filtered.empty:
            st.markdown('<div class="section-title">Complaint details</div>', unsafe_allow_html=True)
            filtered_ids = filtered["ticket_id"].tolist()
            detail_ticket_id = st.selectbox(
                "Choose a complaint to read in full",
                filtered_ids,
                key="admin_detail_ticket",
            )
            detail = get_complaint(detail_ticket_id)
            if detail:
                with st.container(border=True):
                    detail_left, detail_right = st.columns(2)
                    with detail_left:
                        st.write(f"**Ticket ID:** {detail.get('ticket_id', '—')}")
                        st.write(f"**Student:** {detail.get('student_name', '—')}")
                        st.write(f"**Student email:** {detail.get('student_id', '—')}")
                        st.write(f"**Department:** {detail.get('department') or '—'}")
                    with detail_right:
                        st.write(f"**Category:** {detail.get('category', '—')}")
                        st.write(f"**Priority:** {detail.get('priority', '—')}")
                        st.write(f"**Location:** {detail.get('location') or '—'}")
                        st.write(f"**Submitted:** {detail.get('created_at', '—')}")
                    st.markdown("**Student complaint**")
                    st.text_area(
                        "Full complaint description",
                        value=detail.get("complaint", ""),
                        height=130,
                        disabled=True,
                        key=f"admin_complaint_view_{detail_ticket_id}",
                        label_visibility="collapsed",
                    )
                    if detail.get("admin_note"):
                        st.info(f"Admin update: {detail['admin_note']}")

        st.markdown('<div class="section-title">Update complaint status</div>', unsafe_allow_html=True)
        ids = df["ticket_id"].tolist()
        selected_id = st.selectbox("Select ticket", ids)
        selected = get_complaint(selected_id)
        if selected:
            with st.form("update_form"):
                status_options = ["Pending", "In Progress", "Resolved"]
                current_status = selected.get("status", "Pending")
                status_index = status_options.index(current_status) if current_status in status_options else 0
                new_status = st.selectbox("New status", status_options, index=status_index)
                note = st.text_input("Admin update / note", value=selected.get("admin_note") or "", placeholder="Add an update for the student")
                save = st.form_submit_button("Save status update", type="primary", use_container_width=True)
            if save:
                update_status(selected_id, new_status, note.strip())
                st.success(f"{selected_id} updated successfully.")
                st.rerun()

st.markdown('<div class="footer">Built with care by Team OMEGA · PS18 — Complaint Classification System</div>', unsafe_allow_html=True)
