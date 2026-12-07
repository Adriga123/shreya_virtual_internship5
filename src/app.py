
import streamlit as st
import pandas as pd
import json
import fitz
import html

from src.storage import (
    initialize_db,
    save_report,
    list_reports,
    get_report
)

from src.agent_orchestrator import run_agent_orchestrator

from src.defect_analytics import render_defect_analytics
from src.knowledge_base_growth import add_confirmed_resolved_bug
# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="BugScope | Intelligent Bug Diagnosis",
    page_icon="🐞",
    layout="wide",
    initial_sidebar_state="expanded"
)

initialize_db()


# =========================================================
# CUSTOM THEME - EMERALD, SAGE AND WARM BEIGE
# =========================================================

st.markdown("""
<style>

/* Main application */

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background-color: #F5F1E8 !important;
    color: #263A30 !important;
}

/* Main text */

[data-testid="stMain"] h1,
[data-testid="stMain"] h2,
[data-testid="stMain"] h3,
[data-testid="stMain"] h4,
[data-testid="stMain"] p,
[data-testid="stMain"] li,
[data-testid="stMain"] label,
[data-testid="stMain"] span,
[data-testid="stMain"] strong,
[data-testid="stMain"] small,
[data-testid="stMain"] [data-testid="stMarkdownContainer"],
[data-testid="stMain"] [data-testid="stMetricLabel"],
[data-testid="stMain"] [data-testid="stMetricValue"] {
    color: #263A30 !important;
}

h1, h2, h3, h4 {
    color: #263A30 !important;
    font-weight: 700 !important;
}

[data-testid="stCaptionContainer"] {
    color: #526B59 !important;
}

/* Sidebar */

section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {
    background-color: #263A30 !important;
}

section[data-testid="stSidebar"] * {
    color: #F5F1E8 !important;
}

section[data-testid="stSidebar"] hr {
    border-color: #526B59 !important;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label {
    border-radius: 9px !important;
    padding: 9px !important;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background: #3C5747 !important;
}

/* Input fields */

[data-testid="stMain"] input,
[data-testid="stMain"] textarea {
    background-color: #FFFFFF !important;
    color: #263A30 !important;
    -webkit-text-fill-color: #263A30 !important;
    border: 1px solid #A9BEAA !important;
    border-radius: 9px !important;
}

[data-testid="stMain"] input::placeholder,
[data-testid="stMain"] textarea::placeholder {
    color: #718174 !important;
    -webkit-text-fill-color: #718174 !important;
}

[data-testid="stMain"] input:focus,
[data-testid="stMain"] textarea:focus {
    border-color: #176B4D !important;
    box-shadow: 0 0 0 2px #D1E2D2 !important;
}

/* Dropdowns */

[data-testid="stMain"] div[data-baseweb="select"] > div {
    background: #FFFFFF !important;
    border: 1px solid #A9BEAA !important;
    border-radius: 9px !important;
}

[data-testid="stMain"] div[data-baseweb="select"] * {
    color: #263A30 !important;
    -webkit-text-fill-color: #263A30 !important;
}

div[data-baseweb="popover"],
div[data-baseweb="menu"],
div[role="listbox"],
div[role="option"] {
    background: #FFFFFF !important;
}

div[data-baseweb="popover"] *,
div[data-baseweb="menu"] *,
div[role="option"] * {
    color: #263A30 !important;
}

/* Metric cards */

div[data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 1px solid #C7D9C8 !important;
    border-radius: 14px !important;
    padding: 18px !important;
    box-shadow: 0 2px 8px rgba(38, 58, 48, 0.04) !important;
}

div[data-testid="stMetric"] label,
div[data-testid="stMetric"] [data-testid="stMetricValue"],
div[data-testid="stMetric"] [data-testid="stMetricLabel"] {
    color: #263A30 !important;
}

/* Containers */

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF !important;
    border: 1px solid #C7D9C8 !important;
    border-radius: 13px !important;
}

/* Buttons */

.stButton > button,
.stFormSubmitButton > button {
    background: #176B4D !important;
    color: #FFFFFF !important;
    border: 1px solid #176B4D !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    transition: all 0.2s ease !important;
}

.stButton > button *,
.stFormSubmitButton > button * {
    color: #FFFFFF !important;
}

.stButton > button:hover,
.stFormSubmitButton > button:hover {
    background: #10543B !important;
    border-color: #10543B !important;
}

/* Fix View Complete Diagnosis button text */

.stButton > button,
.stButton > button p,
.stButton > button span {
    color: #FFFFFF !important;
}

/* Fix Complete Structured Diagnosis readability */

div[data-testid="stJson"],
div[data-testid="stJson"] * {
    color: #FFFFFF !important;
}

/* Also cover code-style structured diagnosis displays */

.stCodeBlock,
.stCodeBlock pre,
.stCodeBlock code,
.stCodeBlock span {
    color: #FFFFFF !important;
}

/* File uploader */

[data-testid="stFileUploader"],
[data-testid="stFileUploader"] section {
    background: #FFFFFF !important;
    color: #263A30 !important;
    border-radius: 12px !important;
}

[data-testid="stFileUploaderDropzone"] {
    background: #E4EDE3 !important;
    border: 2px dashed #7FA58A !important;
    border-radius: 13px !important;
    transition: all 0.2s ease !important;
}

[data-testid="stFileUploaderDropzone"] *,
[data-testid="stFileUploader"] label,
[data-testid="stFileUploader"] small,
[data-testid="stFileUploader"] span,
[data-testid="stFileUploader"] p {
    color: #263A30 !important;
    -webkit-text-fill-color: #263A30 !important;
}

[data-testid="stFileUploader"] button {
    background: #176B4D !important;
    border: 1px solid #176B4D !important;
    border-radius: 8px !important;
}

[data-testid="stFileUploader"] button * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

[data-testid="stFileUploaderDropzone"]:hover {
    background: #D1E2D2 !important;
    border-color: #176B4D !important;
}

[data-testid="stFileUploaderFile"],
[data-testid="stFileUploaderFile"] > div {
    background: #F5F1E8 !important;
    color: #263A30 !important;
    border: 1px solid #C7D9C8 !important;
    border-radius: 9px !important;
}

[data-testid="stFileUploaderFile"] * {
    color: #263A30 !important;
}

/* Expanders */

[data-testid="stExpander"],
[data-testid="stExpander"] details {
    background: #FFFFFF !important;
    border: 1px solid #C7D9C8 !important;
    border-radius: 11px !important;
}

[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary * {
    color: #263A30 !important;
}

[data-testid="stExpander"] [data-testid="stMarkdownContainer"] * {
    color: #263A30 !important;
}

/* Alerts */

[data-testid="stAlert"] {
    background: #E4EDE3 !important;
    border: 1px solid #A9BEAA !important;
    border-radius: 10px !important;
}

[data-testid="stAlert"] * {
    color: #263A30 !important;
    -webkit-text-fill-color: #263A30 !important;
}

/* Tables */

[data-testid="stDataFrame"] {
    background: #FFFFFF !important;
    border: 1px solid #C7D9C8 !important;
    border-radius: 10px !important;
}

/* Code and logs */

[data-testid="stCode"],
[data-testid="stCodeBlock"],
[data-testid="stCodeBlock"] pre,
[data-testid="stCode"] pre,
pre,
code {
    background: #F0F0E8 !important;
    color: #263A30 !important;
    border: 1px solid #D3DCCF !important;
    border-radius: 8px !important;
}

pre span,
code span {
    color: #263A30 !important;
}

/* Dividers */

hr {
    border-color: #D5DFD3 !important;
}

/* Links */

[data-testid="stMain"] a {
    color: #176B4D !important;
    font-weight: 600 !important;
}

/* Checkboxes */

[data-testid="stMain"] [data-testid="stCheckbox"] label {
    color: #263A30 !important;
}

/* Scrollbar */

::-webkit-scrollbar {
    width: 8px;
}

::-webkit-scrollbar-thumb {
    background: #A9BEAA;
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def metric_card(label, value, help_text=None):

    st.metric(
        label=label,
        value=value,
        help=help_text
    )


def safe_text(value, default="Not available"):

    if value is None:
        return default

    if isinstance(value, (dict, list)):
        return json.dumps(
            value,
            ensure_ascii=False,
            default=str
        )

    text = str(value).strip()

    if not text or text.lower() in {
        "none", "null", "nan", "unknown"
    }:
        return default

    return text


def show_badge(label, color="#176B4D"):

    safe_label = html.escape(str(label or "Unknown"))
    safe_color = html.escape(color)

    st.markdown(
        f"""
        <span style="
            display:inline-block;
            background:{safe_color};
            color:#FFFFFF;
            padding:5px 12px;
            border-radius:20px;
            font-size:12px;
            font-weight:600;">
            {safe_label}
        </span>
        """,
        unsafe_allow_html=True
    )


def show_severity(severity):

    colors = {
        "Critical": "#A93226",
        "High": "#B96A20",
        "Medium": "#386B91",
        "Low": "#176B4D"
    }

    show_badge(
        severity or "Unknown",
        colors.get(severity, "#647267")
    )


def show_agent_status(status):

    colors = {
        "Completed": "#176B4D",
        "Failed": "#A93226",
        "Partial": "#A36A1E",
        "Incomplete": "#647267",
        "Insufficient Evidence": "#8A642C"
    }

    show_badge(
        status or "Unknown",
        colors.get(status, "#647267")
    )


def display_source_link(url):

    if (
        isinstance(url, str)
        and url.startswith(("https://", "http://"))
    ):
        st.markdown(f"[View original source]({url})")


def display_evidence(evidence):

    if not evidence:
        st.info("No supporting evidence is available.")
        return

    for item in evidence:

        if not isinstance(item, dict):
            st.write(safe_text(item))
            continue

        st.markdown(
            f"**{safe_text(item.get('type'))}**"
        )

        if item.get("source"):
            st.caption(f"Source: {item['source']}")

        if item.get("value") is not None:
            st.write(safe_text(item["value"]))


# =========================================================
# BUG REPORT DETAILS
# =========================================================

def display_report_details(report):

    st.markdown("### Bug Details")

    st.write(
        "**Title:**",
        report.get("title", "Not available")
    )

    st.write(
        "**Description:**",
        report.get("description", "Not available")
    )

    if report.get("stack_trace"):

        with st.expander("View Stack Trace"):
            st.code(report["stack_trace"])

    if report.get("error_logs"):

        with st.expander("View Error Logs"):
            st.code(report["error_logs"])

    if report.get("attachment_name"):

        st.write(
            "**Attachment:**",
            report["attachment_name"]
        )


# =========================================================
# M2 AGENT: TRIAGE DISPLAY
# =========================================================

def display_triage(triage):

    st.markdown("### 1. Triage Analysis")

    if not triage:
        st.info("Triage findings are unavailable.")
        return

    col1, col2, col3 = st.columns(3)

    with col1:
        st.write("**Severity**")
        show_severity(triage.get("severity"))

    with col2:
        metric_card(
            "Priority",
            triage.get("priority", "Unknown")
        )

    with col3:
        metric_card(
            "Heuristic confidence",
            f'{triage.get("confidence_score", 0)}%'
        )

    st.write(
        "**Affected component:**",
        safe_text(triage.get("affected_component"))
    )

    st.write(
        "**Reasoning:**",
        safe_text(triage.get("reasoning"))
    )

    with st.expander("View Triage Signals"):

        st.write(
            "**Severity signals:**",
            triage.get("matched_severity_signals", [])
        )

        st.write(
            "**Component signals:**",
            triage.get("matched_component_signals", [])
        )


# =========================================================
# M2 AGENT: LOG ANALYSIS DISPLAY
# =========================================================

def display_log_analysis(log_analysis):

    st.markdown("### 2. Log Analysis")

    if not log_analysis:
        st.info("Log analysis was not completed.")
        return

    if log_analysis.get("status") == "Incomplete":

        st.info(
            "Insufficient log information was provided. "
            "This does not mean the application has no errors."
        )

    col1, col2 = st.columns(2)

    with col1:
        st.write("**Exception type**")
        st.write(
            safe_text(log_analysis.get("exception_type"))
        )

    with col2:
        st.write("**Error message**")
        st.write(
            safe_text(log_analysis.get("error_message"))
        )

    failure = log_analysis.get("failure_point")

    st.write("**Failure point**")

    if isinstance(failure, dict):

        failure_col1, failure_col2 = st.columns(2)

        with failure_col1:
            st.write(
                "File:",
                safe_text(failure.get("file_name"))
            )

            st.write(
                "Class:",
                safe_text(failure.get("class"))
            )

        with failure_col2:
            st.write(
                "Method:",
                safe_text(failure.get("method"))
            )

            st.write(
                "Line number:",
                safe_text(failure.get("line_number"))
            )

    else:
        st.write(safe_text(failure))

    code_path = log_analysis.get("code_path")

    if code_path:

        with st.expander("View Code Path"):

            if isinstance(code_path, list):

                for index, frame in enumerate(
                    code_path,
                    start=1
                ):
                    st.write(f"{index}. {safe_text(frame)}")

            else:
                st.write(safe_text(code_path))

    else:
        st.info("No code path could be extracted.")

    st.write(
        "**Log analysis confidence:**",
        f'{log_analysis.get("confidence_score", 0)}%'
    )


# =========================================================
# M3.1 AGENT: ROOT CAUSE ANALYSIS
# =========================================================

def display_root_cause(root_cause):

    st.markdown("### 3. Root Cause Analysis")

    if not root_cause:
        st.info("Root Cause Agent results are unavailable.")
        return

    show_agent_status(root_cause.get("status"))

    hypotheses = root_cause.get(
        "root_cause_hypotheses", []
    )

    if hypotheses:

        for index, hypothesis in enumerate(
            hypotheses,
            start=1
        ):

            if not isinstance(hypothesis, dict):
                st.write(safe_text(hypothesis))
                continue

            with st.expander(
                f"Hypothesis {index}: "
                f"{safe_text(hypothesis.get('hypothesis'))}",
                expanded=(index == 1)
            ):

                col1, col2 = st.columns(2)

                with col1:
                    metric_card(
                        "Heuristic confidence",
                        f'{hypothesis.get("confidence", 0)}%'
                    )

                with col2:
                    st.write("**Evidence type**")
                    st.write(
                        safe_text(hypothesis.get("evidence_type"))
                    )

                st.write("**Confidence basis**")
                st.write(
                    safe_text(hypothesis.get("confidence_basis"))
                )

                st.markdown("**Current supporting evidence**")

                display_evidence(
                    hypothesis.get("supporting_evidence", [])
                )

                historical_support = hypothesis.get(
                    "historical_support", []
                )

                if historical_support:

                    st.markdown(
                        "**Historical supporting defects**"
                    )

                    for item in historical_support:

                        if not isinstance(item, dict):
                            st.write(safe_text(item))
                            continue

                        st.markdown(
                            f"**{safe_text(item.get('bug_id'))}** — "
                            f"{safe_text(item.get('title'))}"
                        )

                        st.write(
                            "Similarity:",
                            item.get("similarity", "Not available")
                        )

                        st.write(
                            "Resolution:",
                            safe_text(item.get("resolution"))
                        )

                        display_source_link(
                            item.get("source_url")
                        )

                        st.divider()

    else:

        st.info(
            "Insufficient Evidence: no supported root-cause "
            "hypothesis was generated."
        )

    current_evidence = root_cause.get(
        "current_evidence", []
    )

    with st.expander("View All Current Evidence"):
        display_evidence(current_evidence)

    retrieved = root_cause.get(
        "retrieved_defects", []
    )

    with st.expander("View Retrieved Historical Defects"):

        if retrieved:

            for item in retrieved:

                if not isinstance(item, dict):
                    st.write(safe_text(item))
                    continue

                st.markdown(
                    f"**{safe_text(item.get('bug_id'))} — "
                    f"{safe_text(item.get('title'))}**"
                )

                st.write(
                    "Similarity:",
                    item.get("similarity", "Not available")
                )

                st.write(
                    "Resolution:",
                    safe_text(item.get("resolution"))
                )

                display_source_link(
                    item.get("source_url")
                )

                st.divider()

        else:
            st.info("No historical defects were retrieved.")

    limitations = root_cause.get("limitations", [])

    if limitations:

        with st.expander("Root Cause Limitations"):

            for limitation in limitations:
                st.write("•", limitation)


# =========================================================
# M3.2 AGENT: DUPLICATE DETECTION
# =========================================================

def display_duplicate_detection(duplicate):

    st.markdown("### 4. Duplicate Detection")

    if not duplicate:
        st.info(
            "Duplicate Detection Agent results are unavailable."
        )
        return

    show_agent_status(duplicate.get("status"))

    duplicate_status = duplicate.get(
        "duplicate_status",
        "Unknown"
    )

    status_colors = {
        "Duplicate": "#A93226",
        "Related": "#A36A1E",
        "New Issue": "#176B4D",
        "Insufficient Evidence": "#647267"
    }

    st.write("**Issue classification**")

    show_badge(
        duplicate_status,
        status_colors.get(
            duplicate_status,
            "#647267"
        )
    )

    st.write("**Explanation**")

    st.write(
        safe_text(duplicate.get("explanation"))
    )

    matches = duplicate.get("matches", [])

    st.markdown("#### Ranked Matching Reports")

    if matches:

        for index, match in enumerate(
            matches,
            start=1
        ):

            if not isinstance(match, dict):
                st.write(safe_text(match))
                continue

            with st.expander(
                f"Match {index}: "
                f"{safe_text(match.get('title'))}",
                expanded=(index == 1)
            ):

                st.write(
                    "**Bug ID:**",
                    safe_text(match.get("bug_id"))
                )

                st.write(
                    "**Source:**",
                    safe_text(match.get("source"))
                )

                st.write(
                    "**Similarity score:**",
                    match.get("similarity", "Not available")
                )

                st.write(
                    "**Component:**",
                    safe_text(match.get("component"))
                )

                st.write(
                    "**Resolution:**",
                    safe_text(match.get("resolution"))
                )

                if match.get("root_cause"):

                    st.write(
                        "**Root cause:**",
                        match.get("root_cause")
                    )

                display_source_link(
                    match.get("source_url")
                )

    else:
        st.info("No matching reports were found.")

    thresholds = duplicate.get("thresholds", {})

    if thresholds:

        with st.expander("View Classification Thresholds"):
            st.json(thresholds)

    limitations = duplicate.get("limitations", [])

    if limitations:

        with st.expander("Duplicate Detection Limitations"):

            for limitation in limitations:
                st.write("•", limitation)

    st.caption(
        "Similarity scores are ranking indicators, not "
        "probabilities. Duplicate classifications require "
        "manual verification."
    )


# =========================================================
# M3.3 AGENT: REMEDIATION
# =========================================================

def display_remediation(remediation):

    st.markdown("### 5. Remediation Recommendations")

    if not remediation:
        st.info("Remediation Agent results are unavailable.")
        return

    show_agent_status(remediation.get("status"))

    recommendations = remediation.get(
        "recommendations",
        remediation.get("recommended_actions", [])
    )

    if recommendations:

        for index, recommendation in enumerate(
            recommendations,
            start=1
        ):

            if isinstance(recommendation, str):
                recommendation = {
                    "recommendation": recommendation
                }

            if not isinstance(recommendation, dict):
                st.write(safe_text(recommendation))
                continue

            recommendation_text = recommendation.get(
                "recommendation",
                recommendation.get("action")
            )

            with st.expander(
                f"Recommendation {index}: "
                f"{safe_text(recommendation_text)}",
                expanded=(index == 1)
            ):

                st.write(
                    "**Confidence:**",
                    recommendation.get(
                        "confidence",
                        "Not available"
                    )
                )

                st.write(
                    "**Reason:**",
                    safe_text(recommendation.get("reason"))
                )

                st.write(
                    "**Evidence type:**",
                    safe_text(recommendation.get("evidence_type"))
                )

                # --------------------------------------
                # VALIDATION STEPS
                # --------------------------------------

                validation_steps = recommendation.get(
                    "validation_steps", []
                )

                if validation_steps:

                    st.markdown("**Validation steps**")

                    if isinstance(validation_steps, list):

                        for step_index, step in enumerate(
                            validation_steps,
                            start=1
                        ):

                            if isinstance(step, dict):

                                step_text = safe_text(
                                    step.get(
                                        "step",
                                        step.get(
                                            "task",
                                            step.get("description")
                                        )
                                    )
                                )

                                step_status = safe_text(
                                    step.get("status"),
                                    default="Pending"
                                )

                            else:
                                step_text = str(step)
                                step_status = "Pending"

                            st.checkbox(
                                f"{step_text} ({step_status})",
                                key=(
                                    f"validation_{index}_"
                                    f"{step_index}"
                                )
                            )

                    else:
                        st.write(validation_steps)

                else:
                    st.info(
                        "No validation steps are available."
                    )

                # --------------------------------------
                # HISTORICAL SUPPORT
                # --------------------------------------

                historical_support = recommendation.get(
                    "historical_support", []
                )

                if historical_support:

                    st.markdown("**Historical supporting fixes**")

                    for fix in historical_support:

                        if not isinstance(fix, dict):
                            st.write(safe_text(fix))
                            continue

                        st.write(
                            "**Bug ID:**",
                            safe_text(fix.get("bug_id"))
                        )

                        st.write(
                            "**Title:**",
                            safe_text(fix.get("title"))
                        )

                        st.write(
                            "**Resolution:**",
                            safe_text(fix.get("resolution"))
                        )

                        display_source_link(
                            fix.get("source_url")
                        )

                        st.divider()

    else:
        st.info("No remediation recommendations are available.")

    # --------------------------------------
    # HISTORICAL FIX EVIDENCE
    # --------------------------------------

    historical_fixes = remediation.get(
        "historical_fix_evidence",
        remediation.get("historical_fixes", [])
    )

    with st.expander("Historical Fix Evidence"):

        if historical_fixes:

            for fix in historical_fixes:

                if not isinstance(fix, dict):
                    st.write(safe_text(fix))
                    continue

                st.write(
                    "**Bug ID:**",
                    safe_text(fix.get("bug_id"))
                )

                st.write(
                    "**Title:**",
                    safe_text(fix.get("title"))
                )

                st.write(
                    "**Resolution:**",
                    safe_text(fix.get("resolution"))
                )

                st.write(
                    safe_text(
                        fix.get("historical_evidence")
                    )
                )

                display_source_link(
                    fix.get("source_url")
                )

                st.divider()

        else:

            st.info(
                "No relevant confirmed historical FIXED record "
                "was retrieved. Recommendations should be "
                "treated as investigation guidance."
            )

    # --------------------------------------
    # GENERAL BEST PRACTICES
    # --------------------------------------

    best_practices = remediation.get(
        "best_practices", []
    )

    if best_practices:

        with st.expander("General Best Practices"):

            for practice in best_practices:

                if isinstance(practice, dict):
                    st.write(
                        "•",
                        safe_text(practice.get("practice"))
                    )
                else:
                    st.write("•", practice)

    # --------------------------------------
    # DEVELOPER INVESTIGATION CHECKLIST
    # --------------------------------------

    checklist = remediation.get(
        "investigation_checklist", []
    )

    if checklist:

        with st.expander("Developer Investigation Checklist"):

            for index, item in enumerate(checklist):

                if isinstance(item, dict):

                    item = safe_text(
                        item.get(
                            "task",
                            item.get("description")
                        )
                    )

                st.checkbox(
                    str(item),
                    key=f"investigation_{index}"
                )

    # --------------------------------------
    # REMEDIATION LIMITATIONS
    # --------------------------------------

    limitations = remediation.get("limitations", [])

    if limitations:

        with st.expander("Remediation Limitations"):

            for limitation in limitations:
                st.write("•", limitation)


# =========================================================
# COMPLETE M3 DIAGNOSIS DISPLAY
# =========================================================

def display_diagnosis(diagnosis, bug_id="bugscope"):

    if not diagnosis:

        st.warning(
            "No diagnosis information is available for this report."
        )
        return

    orchestration = diagnosis.get(
        "agent_orchestration", {}
    )

    # Support older reports created before M3 integration.

    if not orchestration:

        st.warning(
            "This report does not contain the new M3 agent results."
        )

        legacy = diagnosis.get("legacy_pipeline", {})

        if legacy:

            st.markdown("### Previous Diagnosis")
            st.json(legacy)

        return

    st.markdown("## Complete Diagnosis")

    st.caption(
        "Findings from the five-agent BugScope diagnosis workflow."
    )

    agent_status = orchestration.get(
        "agent_status", {}
    )

    if agent_status:

        st.markdown("### Agent Execution Status")

        agent_names = [
            ("triage", "Triage"),
            ("log_analysis", "Log Analysis"),
            ("root_cause", "Root Cause"),
            ("duplicate_detection", "Duplicate"),
            ("remediation", "Remediation")
        ]

        status_columns = st.columns(5)

        for index, (key, label) in enumerate(agent_names):

            with status_columns[index]:

                st.write(f"**{label}**")

                show_agent_status(
                    agent_status.get(key)
                )

    overall_status = orchestration.get("overall_status")

    if overall_status:

        st.write("**Overall workflow status:**")
        show_agent_status(overall_status)

    st.divider()

    display_triage(
        orchestration.get("triage") or {}
    )

    st.divider()

    display_log_analysis(
        orchestration.get("log_analysis") or {}
    )

    st.divider()

    display_root_cause(
        orchestration.get("root_cause") or {}
    )

    st.divider()

    display_duplicate_detection(
        orchestration.get("duplicate_detection") or {}
    )

    st.divider()

    display_remediation(
        orchestration.get("remediation") or {}
    )

    st.divider()

    st.markdown("### Complete Structured Diagnosis")

    with st.expander("View Full Diagnosis JSON"):

        st.json(diagnosis)

    json_data = json.dumps(
        diagnosis,
        indent=4,
        ensure_ascii=False,
        default=str
    )

    st.download_button(
        label="Download Diagnosis JSON",
        data=json_data,
        file_name=f"bugscope_diagnosis_{bug_id}.json",
        mime="application/json",
        use_container_width=True
    )

    st.caption(
        "BugScope provides prototype diagnostic findings. "
        "Root-cause hypotheses, similarity scores and "
        "recommendations require developer verification."
    )


# =========================================================
# LOAD REPORTS
# =========================================================

reports = list_reports(limit=1000)


# =========================================================
# SIDEBAR NAVIGATION
# =========================================================

with st.sidebar:

    st.markdown("# 🐞 BugScope")

    st.caption(
        "Intelligent Bug Diagnosis Platform"
    )

    st.divider()

    selected_page = st.radio(
    "NAVIGATION",
    [
    "Overview",
    "Submit a Bug",
    "Analysis Reports",
    "Defect Analytics",
    "Knowledge Base Growth",
    "Bug History"

    ],
    label_visibility="visible"
)

    st.divider()

    st.caption(
        "AI-assisted defect analysis workspace"
    )


# =========================================================
# OVERVIEW PAGE
# =========================================================

if selected_page == "Overview":

    st.title("BugScope Dashboard")

    st.write(
        "Monitor bug reports and explore intelligent "
        "diagnosis activity."
    )

    total_reports = len(reports)

    severity_counts = {
        "Critical": 0,
        "High": 0,
        "Medium": 0,
        "Low": 0
    }

    for report in reports:

        severity = report.get("severity")

        if severity in severity_counts:
            severity_counts[severity] += 1

    diagnosed_count = sum(
        1 for report in reports
        if report.get("has_diagnosis")
    )

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        metric_card(
            "Total Bug Reports",
            total_reports
        )

    with col2:
        metric_card(
            "Critical Issues",
            severity_counts["Critical"]
        )

    with col3:
        metric_card(
            "High Priority Issues",
            severity_counts["High"]
        )

    with col4:
        metric_card(
            "Analysis Reports",
            diagnosed_count
        )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.markdown("### Severity Distribution")

        severity_data = pd.DataFrame({
            "Severity": list(severity_counts.keys()),
            "Reports": list(severity_counts.values())
        })

        st.bar_chart(
            severity_data.set_index("Severity")
        )

    with right:

        st.markdown("### Diagnosis Overview")

        st.metric(
            "Reports with saved diagnosis",
            diagnosed_count
        )

        st.metric(
            "Reports awaiting diagnosis",
            total_reports - diagnosed_count
        )

        st.caption(
            "Counts are based on locally saved BugScope reports."
        )

    st.divider()

    st.markdown("### Recent Bug Reports")

    if reports:

        recent_data = []

        for report in reports[:5]:

            recent_data.append({
                "Title": report.get("title", ""),
                "Severity": report.get("severity") or "Unknown",
                "Component": (
                    report.get("affected_component") or "Unknown"
                ),
                "Priority": report.get("priority") or "Unknown",
                "Date": report.get("created_at", "")
            })

        st.dataframe(
            pd.DataFrame(recent_data),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "No bug reports have been submitted yet."
        )

    st.caption(
        "BugScope · Intelligent Bug Diagnosis Platform"
    )


# =========================================================
# SUBMIT A BUG PAGE
# =========================================================

elif selected_page == "Submit a Bug":

    st.title("Submit a Bug")

    st.write(
        "Provide the issue details or upload an existing "
        "bug report to begin intelligent diagnosis."
    )

    with st.form("bug_submission_form"):

        st.markdown("### Basic Information")

        title = st.text_input(
            "Bug Title *",
            placeholder="Example: Application crashes during login"
        )

        description = st.text_area(
            "Bug Description *",
            placeholder=(
                "Describe the issue, steps to reproduce, "
                "and expected behaviour."
            ),
            height=140
        )

        st.markdown("### Technical Information")

        stack_trace = st.text_area(
            "Stack Trace",
            placeholder="Paste the stack trace here...",
            height=120
        )

        error_logs = st.text_area(
            "Application Logs",
            placeholder="Paste application logs here...",
            height=120
        )

        st.markdown("### Upload Supporting Report")

        uploaded_file = st.file_uploader(
            "Upload Bug Report",
            type=["txt", "log", "md", "pdf"],
            help="Supported formats: TXT, LOG, MD and PDF."
        )

        submitted = st.form_submit_button(
            "Analyse Bug",
            use_container_width=True
        )

    if submitted:

        if not title.strip() or not description.strip():

            st.error(
                "Please enter both the bug title and description."
            )

        else:

            attachment_name = ""
            extracted_text = ""
            file_error = None

            if uploaded_file is not None:

                attachment_name = uploaded_file.name
                file_bytes = uploaded_file.read()

                try:

                    if uploaded_file.name.lower().endswith(".pdf"):

                        pdf_document = fitz.open(
                            stream=file_bytes,
                            filetype="pdf"
                        )

                        extracted_text = "\n".join(
                            page.get_text()
                            for page in pdf_document
                        )

                        pdf_document.close()

                    else:

                        extracted_text = file_bytes.decode(
                            "utf-8",
                            errors="replace"
                        )

                except Exception as exc:

                    file_error = str(exc)

            if file_error:

                st.error(
                    f"Could not read the uploaded file: {file_error}"
                )

            else:

                bug_report = {
                    "title": title.strip(),
                    "description": description.strip(),
                    "stack_trace": stack_trace.strip(),
                    "error_logs": "\n".join(
                        item
                        for item in [
                            error_logs.strip(),
                            extracted_text.strip()
                        ]
                        if item
                    ),
                    "attachment_name": attachment_name
                }

                with st.spinner(
                    "Running the five BugScope diagnosis agents..."
                ):

                    try:

                        # Run the five M2 and M3 agents.

                        orchestration = run_agent_orchestrator(
                            bug_report
                        )

                        # Save the complete M3 diagnosis.

                        complete_diagnosis = {
                            "agent_orchestration": orchestration
                        }

                        bug_id = save_report(
                            title=title.strip(),
                            description=description.strip(),
                            stack_trace=stack_trace.strip(),
                            error_logs=bug_report["error_logs"],
                            attachment_name=attachment_name,
                            triage_result=orchestration.get("triage"),
                            diagnosis=complete_diagnosis
                        )

                        st.success(
                            "Bug report analysed and saved successfully!"
                        )

                        st.write(
                            "**Bug ID:**",
                            bug_id
                        )

                        st.divider()

                        display_diagnosis(
                            complete_diagnosis,
                            bug_id
                        )

                        st.info(
                            "You can view this saved report later under "
                            "Analysis Reports or Bug History."
                        )

                        st.cache_data.clear()

                    except Exception as exc:

                        st.error(
                            f"An error occurred during diagnosis: {exc}"
                        )


# =========================================================
# ANALYSIS REPORTS PAGE
# =========================================================

elif selected_page == "Analysis Reports":

    st.title("Analysis Reports")

    st.write(
        "Explore complete diagnosis results generated "
        "by the BugScope agents."
    )

    diagnosed_reports = [
        report for report in reports
        if report.get("has_diagnosis")
    ]

    if diagnosed_reports:

        report_options = {
            (
                f'{report.get("title", "Untitled")} | '
                f'{report.get("bug_id", "")[:8]}'
            ): report.get("bug_id")
            for report in diagnosed_reports
        }

        selected_report_label = st.selectbox(
            "Choose a Bug Report",
            list(report_options.keys())
        )

        selected_bug_id = report_options[
            selected_report_label
        ]

        selected_report = get_report(
            selected_bug_id
        )

        if selected_report:

            st.divider()

            display_report_details(
                selected_report
            )

            st.divider()

            display_diagnosis(
                selected_report.get("diagnosis"),
                selected_bug_id
            )

    else:

        st.info(
            "No saved analysis reports are available yet. "
            "Submit a bug to generate a diagnosis."
        )


# =========================================================
# BUG HISTORY PAGE
# =========================================================
elif selected_page == "Defect Analytics":
    render_defect_analytics()
    
elif selected_page == "Knowledge Base Growth":

    st.title("Knowledge Base Growth")

    st.write(
        "Add resolved bugs with confirmed fixes "
        "to the historical knowledge base."
    )

    st.divider()

    st.subheader("Submit a Verified Resolution")
    

    with st.form("knowledge_base_growth_form"):

        bug_id = st.text_input("Bug ID")
        title = st.text_input("Bug Title")

        description = st.text_area(
            "Bug Description"
        )

        component = st.text_input(
            "Affected Component"
        )

        error_info = st.text_area(
            "Error Information / Stack Trace"
        )

        root_cause = st.text_area(
            "Confirmed Root Cause"
        )

        resolution_details = st.text_area(
            "Resolution Details / Fix Applied"
        )

        confirmed_fix = st.checkbox(
            "I confirm that this fix has been implemented and verified."
        )

        submitted = st.form_submit_button(
            "Add to Knowledge Base"
        )

    if submitted:

        bug = {
            "bug_id": bug_id,
            "title": title,
            "description": description,
            "component": component,
            "error_info": error_info,
            "root_cause": root_cause,
            "resolution_details": resolution_details,
            "confirmed_fix": confirmed_fix
        }

        result = add_confirmed_resolved_bug(bug)

        if result["success"]:
            st.success(result["message"])
            st.metric(
                "Total Knowledge Base Records",
                result["total_records"]
            )
        else:
            st.error(result["message"])
elif selected_page == "Bug History":

    st.title("Bug History")

    st.write(
        "Search, filter and explore previously submitted "
        "bug reports."
    )

    if reports:

        search_text = st.text_input(
            "Search by bug title",
            placeholder="Enter a title or keyword..."
        )

        severity_options = [
            "All",
            "Critical",
            "High",
            "Medium",
            "Low",
            "Unknown"
        ]

        selected_severity = st.selectbox(
            "Filter by Severity",
            severity_options
        )

        filtered_reports = []

        for report in reports:

            report_title = str(
                report.get("title", "")
            ).lower()

            severity = (
                report.get("severity") or "Unknown"
            )

            matches_search = (
                search_text.lower() in report_title
            )

            matches_severity = (
                selected_severity == "All"
                or severity == selected_severity
            )

            if matches_search and matches_severity:
                filtered_reports.append(report)

        st.write(
            f"**{len(filtered_reports)} report(s) found**"
        )

        history_data = []

        for report in filtered_reports:

            history_data.append({

                "Bug ID": report.get(
                    "bug_id", ""
                )[:8],

                "Title": report.get("title", ""),

                "Severity": (
                    report.get("severity") or "Unknown"
                ),

                "Component": (
                    report.get("affected_component") or "Unknown"
                ),

                "Priority": (
                    report.get("priority") or "Unknown"
                ),

                "Created At": report.get("created_at", "")
            })

        if history_data:

            st.dataframe(
                pd.DataFrame(history_data),
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            history_options = {
                (
                    f'{report.get("title", "Untitled")} | '
                    f'{report.get("bug_id", "")[:8]}'
                ): report.get("bug_id")
                for report in filtered_reports
            }

            selected_history_label = st.selectbox(
                "View Report Details",
                list(history_options.keys())
            )

            selected_history_id = history_options[
                selected_history_label
            ]

            history_report = get_report(
                selected_history_id
            )

            if history_report:

                display_report_details(
                    history_report
                )

                st.write(
                    "**Severity:**",
                    history_report.get("severity") or "Unknown"
                )

                st.write(
                    "**Priority:**",
                    history_report.get("priority") or "Unknown"
                )

                diagnosis = history_report.get("diagnosis")

                if diagnosis:

                    with st.expander(
                        "View Complete Diagnosis",
                        expanded=False
                    ):

                        display_diagnosis(
                            diagnosis,
                            selected_history_id
                        )

                else:

                    st.info(
                        "No diagnosis is saved for this report."
                    )

        else:

            st.info(
                "No reports match your search and severity filter."
            )

    else:

        st.info(
            "No bug reports have been submitted yet."
        )