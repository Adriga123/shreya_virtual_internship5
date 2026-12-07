
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "submissions.db"


def load_analytics_data():
    """Load bug reports and extract available agent findings."""

    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute("""
            SELECT
                bug_id,
                title,
                description,
                status,
                created_at,
                severity,
                priority,
                category,
                affected_component,
                diagnosis_json
            FROM bug_reports
            ORDER BY created_at DESC
        """).fetchall()

        columns = [
            "bug_id", "title", "description", "status",
            "created_at", "severity", "priority", "category",
            "affected_component", "diagnosis_json"
        ]

    records = []

    for row in rows:
        report = dict(zip(columns, row))

        try:
            diagnosis = json.loads(
                report.get("diagnosis_json") or "{}"
            )
        except (ValueError, TypeError):
            diagnosis = {}

        orchestration = diagnosis.get("agent_orchestration") or {}

        triage = orchestration.get("triage") or {}
        log_analysis = orchestration.get("log_analysis") or {}
        root_cause = orchestration.get("root_cause") or {}
        duplicate = orchestration.get("duplicate_detection") or {}
        remediation = orchestration.get("remediation") or {}

        severity = report.get("severity") or triage.get("severity")
        priority = report.get("priority") or triage.get("priority")

        component = (
            report.get("affected_component")
            or report.get("category")
            or triage.get("component")
            or triage.get("affected_component")
        )

        exception_type = log_analysis.get("exception_type")
        error_message = log_analysis.get("error_message")
        failure_point = log_analysis.get("failure_point")

        hypotheses = root_cause.get("root_cause_hypotheses") or []
        root_cause_text = None

        if hypotheses:
            root_cause_text = hypotheses[0].get("hypothesis")

        duplicate_status = duplicate.get("duplicate_status")

        recommendations = remediation.get("recommendations") or []
        remediation_text = None

        if recommendations:
            remediation_text = (
                recommendations[0].get("title")
                or recommendations[0].get("action")
            )

        records.append({
            "bug_id": report.get("bug_id"),
            "title": report.get("title"),
            "created_at": report.get("created_at"),
            "severity": severity,
            "priority": priority,
            "component": component,
            "exception_type": exception_type,
            "error_message": error_message,
            "failure_point": failure_point,
            "root_cause": root_cause_text,
            "duplicate_status": duplicate_status,
            "remediation": remediation_text,
            "has_triage": bool(triage),
            "has_log_analysis": bool(log_analysis),
            "has_root_cause": bool(root_cause),
            "has_duplicate_detection": bool(duplicate),
            "has_remediation": bool(remediation),
        })

    return pd.DataFrame(records)


def load_resolution_data():
    """Load resolution details from the historical ChromaDB knowledge base."""

    from src.semantic_retrieval import get_collection

    collection = get_collection()

    data = collection.get(
        include=["metadatas"]
    )

    records = []

    for metadata in data.get("metadatas") or []:
        metadata = metadata or {}

        resolution = metadata.get("resolution")
        status = metadata.get("status")

        if not resolution:
            continue

        normalized_status = str(status or "").strip().upper()
        normalized_resolution = str(resolution).strip().upper()

        if (
            normalized_status == "RESOLVED"
            and normalized_resolution == "FIXED"
        ):
            resolution_category = "Confirmed Fixed"

        elif normalized_status == "RESOLVED":
            resolution_category = normalized_resolution.title()

        else:
            resolution_category = "Documented Resolution - Unverified"

        records.append({
            "bug_id": metadata.get("bug_id") or "Unknown",
            "title": metadata.get("title") or "Untitled defect",
            "component": metadata.get("component") or "Unknown",
            "project": metadata.get("project") or "Unknown",
            "status": status or "Not specified",
            "resolution": resolution,
            "resolution_category": resolution_category,
            "source": metadata.get("source") or "Not specified",
        })

    return pd.DataFrame(records)


def build_semantic_clusters(similarity_threshold=0.78):
    """
    Group historical knowledge-base defects using
    cosine similarity between their existing embeddings.

    Clusters represent connected groups of related records.
    They do not necessarily represent confirmed duplicates.
    """

    from src.semantic_retrieval import get_collection

    collection = get_collection()

    data = collection.get(
        include=["metadatas", "documents", "embeddings"]
    )

    ids = data.get("ids") or []
    metadatas = data.get("metadatas") or []
    embeddings = data.get("embeddings")

    if not ids or embeddings is None:
        return []

    vectors = np.asarray(embeddings, dtype=float)

    if vectors.ndim != 2 or len(vectors) != len(ids):
        return []

    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    normalized = vectors / norms

    similarity_matrix = normalized @ normalized.T

    parent = list(range(len(ids)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]

        return index

    def union(first, second):
        root_first = find(first)
        root_second = find(second)

        if root_first != root_second:
            parent[root_second] = root_first

    for first in range(len(ids)):
        for second in range(first + 1, len(ids)):
            similarity = float(
                similarity_matrix[first, second]
            )

            if similarity >= similarity_threshold:
                union(first, second)

    groups = {}

    for index in range(len(ids)):
        root = find(index)
        groups.setdefault(root, []).append(index)

    clusters = []

    for members in groups.values():

        if len(members) < 2:
            continue

        pair_scores = []

        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                pair_scores.append(
                    float(
                        similarity_matrix[
                            members[i], members[j]
                        ]
                    )
                )

        cluster_records = []

        for index in members:
            metadata = metadatas[index] or {}

            cluster_records.append({
                "bug_id": metadata.get("bug_id"),
                "title": metadata.get("title") or "Untitled defect",
                "component": metadata.get("component") or "Unknown",
                "project": metadata.get("project") or "Unknown",
                "resolution": metadata.get("resolution") or "Not available",
            })

        clusters.append({
            "size": len(cluster_records),
            "average_similarity": round(
                sum(pair_scores) / len(pair_scores), 4
            ),
            "members": cluster_records
        })

    clusters.sort(
        key=lambda cluster: (
            cluster["size"],
            cluster["average_similarity"]
        ),
        reverse=True
    )

    return clusters


def render_defect_analytics():
    """Render the M4.1 Defect Pattern Analytics page."""

    st.title("Defect Pattern Analytics")

    st.caption(
        "Analyze recurring defects, error patterns, components, "
        "severity and diagnosis trends."
    )

    # --------------------------------------------------
    # DATE INPUT TEXT STYLING
    # --------------------------------------------------

    st.markdown(
        """
        <style>
        div[data-testid="stDateInput"] input,
        div[data-testid="stDateInput"] input::placeholder,
        div[data-testid="stDateInput"] [data-baseweb="input"] *,
        div[data-testid="stDateInput"] [data-baseweb="base-input"] * {
            color: #FFFFFF !important;
            -webkit-text-fill-color: #FFFFFF !important;
            opacity: 1 !important;
        }

        div[data-testid="stDateInput"] label {
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True
    )

    df = load_analytics_data()

    if df.empty:
        st.info("No bug reports are available for analytics yet.")
        return

    df["created_at"] = pd.to_datetime(
        df["created_at"], errors="coerce", utc=True
    )

    total_reports = len(df)

    # --------------------------------------------------
    # FILTERS
    # --------------------------------------------------

    st.subheader("Filter Defect Records")

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:
        components = sorted(
            df["component"].dropna().astype(str).unique().tolist()
        )

        selected_components = st.multiselect(
            "Affected Component",
            components,
            default=components,
            key="analytics_component_filter"
        )

        severities = sorted(
            df["severity"].dropna().astype(str).unique().tolist()
        )

        selected_severities = st.multiselect(
            "Severity",
            severities,
            default=severities,
            key="analytics_severity_filter"
        )

    with filter_col2:
        priorities = sorted(
            df["priority"].dropna().astype(str).unique().tolist()
        )

        selected_priorities = st.multiselect(
            "Priority",
            priorities,
            default=priorities,
            key="analytics_priority_filter"
        )

        exceptions = sorted(
            df["exception_type"].dropna().astype(str).unique().tolist()
        )

        selected_exceptions = st.multiselect(
            "Exception Type",
            exceptions,
            default=exceptions,
            key="analytics_exception_filter"
        )

    # --------------------------------------------------
    # APPLY FILTERS
    # --------------------------------------------------

    filtered = df.copy()

    if components:
        filtered = filtered[
            filtered["component"].astype(str).isin(selected_components)
        ]

    if severities:
        filtered = filtered[
            filtered["severity"].astype(str).isin(selected_severities)
        ]

    if priorities:
        filtered = filtered[
            filtered["priority"].astype(str).isin(selected_priorities)
        ]

    if exceptions:
        filtered = filtered[
            filtered["exception_type"].astype(str).isin(selected_exceptions)
        ]

    # --------------------------------------------------
    # DATE FILTER
    # --------------------------------------------------

    if not filtered.empty:
        valid_dates = filtered["created_at"].dropna()

        if not valid_dates.empty:
            min_date = valid_dates.min().date()
            max_date = valid_dates.max().date()

            date_range = st.date_input(
                "Date Range",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
                key="analytics_date_filter"
            )

            if (
                isinstance(date_range, (tuple, list))
                and len(date_range) == 2
            ):
                start_date, end_date = date_range

                filtered_dates = filtered["created_at"].dt.date

                filtered = filtered[
                    filtered_dates.notna()
                    & (filtered_dates >= start_date)
                    & (filtered_dates <= end_date)
                ]

    if filtered.empty:
        st.warning("No defect records match the selected filters.")
        return

    # --------------------------------------------------
    # SUMMARY METRICS
    # --------------------------------------------------

    st.divider()
    st.subheader("Defect Overview")

    total = len(filtered)

    known_severity = filtered["severity"].notna().sum()
    known_components = filtered["component"].notna().sum()

    full_diagnosis = (
        filtered["has_triage"]
        & filtered["has_log_analysis"]
        & filtered["has_root_cause"]
        & filtered["has_duplicate_detection"]
        & filtered["has_remediation"]
    ).sum()

    metric1, metric2, metric3, metric4 = st.columns(4)

    metric1.metric("Total Defects", total)
    metric2.metric("Known Severity", int(known_severity))
    metric3.metric("Identified Components", int(known_components))
    metric4.metric("Complete Diagnoses", int(full_diagnosis))

    st.caption(
        f"Showing {total} of {total_reports} stored bug reports. "
        "Missing classifications are excluded from category counts."
    )

    # --------------------------------------------------
    # SEVERITY AND PRIORITY
    # --------------------------------------------------

    st.divider()
    st.subheader("Severity and Priority Distribution")

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        severity_counts = (
            filtered["severity"]
            .dropna()
            .value_counts()
            .rename_axis("Severity")
            .to_frame("Defect Count")
        )

        st.markdown("**Severity Distribution**")

        if not severity_counts.empty:
            st.bar_chart(severity_counts)
        else:
            st.info("No severity information available.")

    with chart_col2:
        priority_counts = (
            filtered["priority"]
            .dropna()
            .value_counts()
            .rename_axis("Priority")
            .to_frame("Defect Count")
        )

        st.markdown("**Priority Distribution**")

        if not priority_counts.empty:
            st.bar_chart(priority_counts)
        else:
            st.info("No priority information available.")

    # --------------------------------------------------
    # COMPONENT ANALYTICS
    # --------------------------------------------------

    st.divider()
    st.subheader("Component-wise Defect Analysis")

    component_counts = (
        filtered["component"]
        .dropna()
        .value_counts()
        .rename_axis("Component")
        .to_frame("Defect Count")
    )

    if not component_counts.empty:
        st.bar_chart(component_counts)
    else:
        st.info("No component information available.")

    # --------------------------------------------------
    # ERROR PATTERNS
    # --------------------------------------------------

    st.divider()
    st.subheader("Recurring Error and Exception Patterns")

    exception_counts = (
        filtered["exception_type"]
        .dropna()
        .value_counts()
        .rename_axis("Exception Type")
        .to_frame("Occurrences")
    )

    if not exception_counts.empty:
        st.bar_chart(exception_counts)
        st.dataframe(
            exception_counts,
            use_container_width=True
        )
    else:
        st.info("No exception information is available.")

    # --------------------------------------------------
    # ROOT CAUSE PATTERNS
    # --------------------------------------------------

    st.divider()
    st.subheader("Recurring Root Cause Patterns")

    root_counts = (
        filtered["root_cause"]
        .dropna()
        .value_counts()
        .rename_axis("Root Cause Hypothesis")
        .to_frame("Occurrences")
    )

    if not root_counts.empty:
        st.bar_chart(root_counts)
        st.dataframe(
            root_counts,
            use_container_width=True
        )
    else:
        st.info(
            "Root-cause patterns are unavailable for records "
            "without Root Cause Agent results."
        )

    # --------------------------------------------------
    # SEMANTIC DEFECT CLUSTERING
    # --------------------------------------------------

    st.divider()
    st.subheader("Semantic Defect Clusters")

    st.caption(
        "Groups related historical defects using embeddings "
        "and cosine similarity from the existing ChromaDB knowledge base. "
        "Related defects are not necessarily duplicates."
    )

    similarity_threshold = st.slider(
        "Minimum pairwise similarity",
        min_value=0.40,
        max_value=0.75,
        value=0.55,
        step=0.05,
        key="analytics_cluster_threshold",
        help=(
            "Two records are directly connected when their cosine "
            "similarity meets this threshold. Connected records can "
            "form a cluster through intermediate matches."
        )
    )

    try:
        clusters = build_semantic_clusters(
            similarity_threshold=similarity_threshold
        )

        from src.semantic_retrieval import get_collection

        knowledge_base_total = get_collection().count()

        clustered_defects = sum(
            cluster["size"] for cluster in clusters
        )

        cluster_metric1, cluster_metric2, cluster_metric3 = st.columns(3)

        cluster_metric1.metric(
            "Related Clusters",
            len(clusters)
        )

        cluster_metric2.metric(
            "Defects in Clusters",
            clustered_defects
        )

        cluster_metric3.metric(
            "Unclustered Records",
            max(0, knowledge_base_total - clustered_defects)
        )

        if clusters:
            for index, cluster in enumerate(clusters, start=1):

                with st.expander(
                    f"Cluster {index} — {cluster['size']} related defects"
                ):
                    st.metric(
                        "Average Pairwise Similarity",
                        f"{cluster['average_similarity']:.2%}"
                    )

                    cluster_table = pd.DataFrame(
                        cluster["members"]
                    )

                    st.dataframe(
                        cluster_table,
                        use_container_width=True,
                        hide_index=True
                    )
        else:
            st.info(
                "No related defect clusters were found "
                "at this similarity threshold."
            )

    except Exception as exc:
        st.warning(
            f"Semantic clustering could not be completed: {exc}"
        )

    # --------------------------------------------------
    # DUPLICATE ANALYSIS
    # --------------------------------------------------

    st.divider()
    st.subheader("Duplicate Detection Patterns")

    duplicate_counts = (
        filtered["duplicate_status"]
        .dropna()
        .value_counts()
        .rename_axis("Classification")
        .to_frame("Defect Count")
    )

    if not duplicate_counts.empty:
        st.bar_chart(duplicate_counts)
    else:
        st.info("No duplicate-detection results are available.")

    # --------------------------------------------------
    # REMEDIATION PATTERNS
    # --------------------------------------------------

    st.divider()
    st.subheader("Common Remediation Recommendations")

    remediation_counts = (
        filtered["remediation"]
        .dropna()
        .value_counts()
        .head(10)
        .rename_axis("Recommendation")
        .to_frame("Occurrences")
    )

    if not remediation_counts.empty:
        st.dataframe(
            remediation_counts,
            use_container_width=True
        )
    else:
        st.info("No remediation recommendations are available.")

    # --------------------------------------------------
    # RESOLUTION ANALYTICS
    # --------------------------------------------------

    st.divider()
    st.subheader("Historical Resolution Analytics")

    st.caption(
        "Resolution patterns from the historical knowledge base. "
        "These records are separate from newly submitted bug reports."
    )

    try:
        resolution_df = load_resolution_data()

        if resolution_df.empty:
            st.info(
                "No historical resolution information is available."
            )

        else:
            total_kb_resolutions = len(resolution_df)

            confirmed_fixed = (
                resolution_df["resolution_category"]
                == "Confirmed Fixed"
            ).sum()

            unverified = (
                resolution_df["resolution_category"]
                == "Documented Resolution - Unverified"
            ).sum()

            other_outcomes = (
                total_kb_resolutions
                - confirmed_fixed
                - unverified
            )

            resolution_metric1, resolution_metric2, resolution_metric3, resolution_metric4 = st.columns(4)

            resolution_metric1.metric(
                "Records with Resolution",
                total_kb_resolutions
            )

            resolution_metric2.metric(
                "Confirmed Fixed",
                int(confirmed_fixed)
            )

            resolution_metric3.metric(
                "Other Resolved Outcomes",
                int(other_outcomes)
            )

            resolution_metric4.metric(
                "Unverified Documentation",
                int(unverified)
            )

            st.markdown("**Resolution Category Distribution**")

            category_counts = (
                resolution_df["resolution_category"]
                .value_counts()
                .rename_axis("Resolution Category")
                .to_frame("Record Count")
            )

            st.bar_chart(category_counts)

            st.markdown("**Common Historical Resolution Actions**")

            action_counts = (
                resolution_df["resolution"]
                .value_counts()
                .head(10)
                .rename_axis("Resolution")
                .to_frame("Occurrences")
            )

            st.dataframe(
                action_counts,
                use_container_width=True
            )

            st.markdown("**Confirmed Historical Fixes**")

            confirmed_df = resolution_df[
                resolution_df["resolution_category"]
                == "Confirmed Fixed"
            ][
                [
                    "bug_id",
                    "title",
                    "component",
                    "project",
                    "status",
                    "resolution"
                ]
            ]

            if not confirmed_df.empty:
                st.dataframe(
                    confirmed_df,
                    use_container_width=True,
                    hide_index=True
                )
            else:
                st.info(
                    "No records with both RESOLVED status "
                    "and FIXED resolution were found."
                )

            st.markdown("**All Historical Resolution Records**")

            st.dataframe(
                resolution_df[
                    [
                        "bug_id",
                        "title",
                        "component",
                        "status",
                        "resolution",
                        "resolution_category"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Only records marked RESOLVED with a FIXED resolution "
                "are counted as confirmed historical fixes. "
                "Illustrative records without a resolved status are "
                "shown as unverified documentation."
            )

    except Exception as exc:
        st.warning(
            f"Historical resolution analytics could not be loaded: {exc}"
        )

    # --------------------------------------------------
    # TIME-BASED ANALYSIS
    # --------------------------------------------------

    st.divider()
    st.subheader("Defect Submission Trend")

    trend_data = filtered.dropna(subset=["created_at"]).copy()

    if not trend_data.empty:
        trend_data["Date"] = (
            trend_data["created_at"].dt.date.astype(str)
        )

        daily_counts = (
            trend_data.groupby("Date")
            .size()
            .rename("Defect Submissions")
            .to_frame()
        )

        st.line_chart(daily_counts)
    else:
        st.info("Submission timestamps are unavailable.")

    # --------------------------------------------------
    # AGENT DATA COVERAGE
    # --------------------------------------------------

    st.divider()
    st.subheader("Agent Analysis Coverage")

    coverage = pd.DataFrame({
        "Agent": [
            "Triage",
            "Log Analysis",
            "Root Cause",
            "Duplicate Detection",
            "Remediation"
        ],
        "Reports with Results": [
            int(filtered["has_triage"].sum()),
            int(filtered["has_log_analysis"].sum()),
            int(filtered["has_root_cause"].sum()),
            int(filtered["has_duplicate_detection"].sum()),
            int(filtered["has_remediation"].sum())
        ]
    })

    coverage["Coverage (%)"] = (
        coverage["Reports with Results"] / total * 100
    ).round(1)

    st.dataframe(
        coverage,
        use_container_width=True
    )

    # --------------------------------------------------
    # DEFECT RECORD TABLE
    # --------------------------------------------------

    st.divider()
    st.subheader("Filtered Defect Records")

    display_columns = [
        "bug_id",
        "title",
        "severity",
        "priority",
        "component",
        "exception_type",
        "duplicate_status",
        "created_at"
    ]

    display_df = filtered[display_columns].copy()

    display_df["created_at"] = (
        display_df["created_at"].astype(str)
    )

    st.dataframe(
        display_df,
        use_container_width=True,
        hide_index=True
    )
