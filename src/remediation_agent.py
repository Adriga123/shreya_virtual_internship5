
try:
    from src.semantic_retrieval import retrieve_related_defects
except ModuleNotFoundError:
    from semantic_retrieval import retrieve_related_defects


# --------------------------------------------------
# UTILITIES
# --------------------------------------------------

def safe_text(value):
    if value is None:
        return ""

    text = str(value).strip()

    if text.lower() in {"none", "null", "nan", "unknown"}:
        return ""

    return text


# --------------------------------------------------
# HISTORICAL FIX EVIDENCE
# --------------------------------------------------

MIN_HISTORICAL_FIX_SIMILARITY = 0.50


def get_confirmed_historical_fixes(matches):
    """
    Include only historical records that:

    1. Are explicitly marked FIXED.
    2. Meet the minimum semantic similarity threshold.

    Similarity is a ranking score, not a probability.
    """

    confirmed_fixes = []

    for match in matches:

        resolution = safe_text(
            match.get("resolution")
        ).upper()

        similarity = match.get("similarity", 0)

        try:
            similarity = float(similarity)
        except (TypeError, ValueError):
            continue

        if resolution != "FIXED":
            continue

        if similarity < MIN_HISTORICAL_FIX_SIMILARITY:
            continue

        confirmed_fixes.append({
            "bug_id": match.get("bug_id"),
            "title": match.get("title"),
            "resolution": resolution,
            "source": match.get("source"),
            "source_url": match.get("source_url"),
            "similarity": similarity,
            "historical_evidence": (
                "Historical record explicitly marked FIXED "
                "and passed the minimum semantic similarity "
                "threshold. The exact implementation details "
                "must still be verified from the original source."
            )
        })

    return confirmed_fixes


# --------------------------------------------------
# RECOMMENDATION BUILDER
# --------------------------------------------------

def create_recommendation(
    title,
    action,
    reason,
    evidence_type,
    confidence,
    validation_steps,
    historical_support=None
):
    return {
        "title": title,
        "action": action,
        "reason": reason,
        "evidence_type": evidence_type,
        "confidence": confidence,
        "confidence_basis": (
            "Heuristic engineering assessment, "
            "not a calibrated probability."
        ),
        "historical_support": historical_support or [],
        "validation_steps": [
            {
                "step": step,
                "status": "Pending"
            }
            for step in validation_steps
        ]
    }


# --------------------------------------------------
# REMEDIATION AGENT
# --------------------------------------------------

def run_remediation_agent(
    bug_report,
    triage_result=None,
    log_analysis_result=None,
    root_cause_result=None,
    duplicate_result=None,
    top_k=5
):
    """
    Generate evidence-based remediation recommendations.

    Inputs:
    - Current bug report
    - M2 triage findings
    - M2 log findings
    - M3 root cause findings
    - M3 duplicate findings
    - Historical defect resolutions
    """

    result = {
        "agent": "Remediation Agent",
        "status": "Completed",
        "recommendations": [],
        "historical_fix_evidence": [],
        "best_practices": [],
        "investigation_checklist": [],
        "limitations": []
    }

    try:

        triage_result = triage_result or {}
        log_analysis_result = log_analysis_result or {}
        root_cause_result = root_cause_result or {}
        duplicate_result = duplicate_result or {}

        # --------------------------------------
        # 1. Retrieve relevant historical bugs
        # --------------------------------------

        historical_matches = retrieve_related_defects(
            bug_report=bug_report,
            triage=triage_result,
            log_analysis=log_analysis_result,
            top_k=top_k
        )

        confirmed_fixes = get_confirmed_historical_fixes(
            historical_matches
        )

        result["historical_fix_evidence"] = confirmed_fixes

        # --------------------------------------
        # 2. Collect current evidence
        # --------------------------------------

        exception_type = safe_text(
            log_analysis_result.get("exception_type")
        )

        error_message = safe_text(
            log_analysis_result.get("error_message")
        )

        failure_point = safe_text(
            log_analysis_result.get("failure_point")
        )

        code_path = safe_text(
            log_analysis_result.get("code_path")
        )

        combined_errors = (
            exception_type + " " + error_message
        ).lower()

        # --------------------------------------
        # 3. Identify root-cause hypotheses
        # --------------------------------------

        hypotheses = root_cause_result.get(
            "root_cause_hypotheses", []
        )

        hypothesis_text = " ".join(
            safe_text(item.get("hypothesis"))
            for item in hypotheses
            if isinstance(item, dict)
        ).lower()

        null_signals = [
            "nullpointer",
            "null pointer",
            "null or missing",
            "null validation",
            "null value"
        ]

        network_signals = [
            "timeout",
            "connection refused",
            "connection reset",
            "network",
            "dns"
        ]

        null_detected = (
            any(signal in combined_errors for signal in null_signals)
            or any(signal in hypothesis_text for signal in null_signals)
        )

        network_detected = (
            any(signal in combined_errors for signal in network_signals)
            or any(signal in hypothesis_text for signal in network_signals)
        )

        # --------------------------------------
        # 4. Null-related recommendations
        # --------------------------------------

        if null_detected:

            related_fixes = [
                fix for fix in confirmed_fixes
                if (
                    "null" in safe_text(fix.get("title")).lower()
                    or "null" in safe_text(
                        fix.get("historical_evidence")
                    ).lower()
                )
            ]

            recommendation = create_recommendation(
                title="Validate nullable values before access",

                action=(
                    "Inspect the identified failure point and "
                    "verify whether the user object or another "
                    "required value can be null. If confirmed, "
                    "add appropriate null validation and handle "
                    "the missing-value condition before accessing "
                    "object properties."
                ),

                reason=(
                    "The current log findings or root-cause "
                    "hypothesis indicate a possible null-reference "
                    "problem."
                ),

                evidence_type="Agent reasoning + current evidence",

                confidence=85,

                validation_steps=[
                    "Inspect the reported failure point and surrounding code.",
                    "Reproduce the issue with a missing or null input.",
                    "Verify that null validation handles the input safely.",
                    "Run login or affected-module regression tests."
                ],

                historical_support=related_fixes
            )

            result["recommendations"].append(recommendation)

            result["best_practices"].append({
                "practice": (
                    "Validate external inputs and required objects "
                    "before dereferencing them."
                ),
                "source_type": "General engineering best practice"
            })

            result["investigation_checklist"].append(
                "Inspect object initialization and null handling."
            )

        # --------------------------------------
        # 5. Network-related recommendations
        # --------------------------------------

        if network_detected:

            recommendation = create_recommendation(
                title="Investigate network and timeout handling",

                action=(
                    "Inspect the failing network operation, "
                    "connection configuration and timeout settings. "
                    "If a transient network failure is confirmed, "
                    "consider bounded retries with appropriate "
                    "backoff and connection cleanup."
                ),

                reason=(
                    "Current error findings or root-cause hypotheses "
                    "indicate a possible network communication issue."
                ),

                evidence_type="Agent reasoning + current evidence",

                confidence=80,

                validation_steps=[
                    "Reproduce the issue under network failure conditions.",
                    "Inspect timeout and connection configuration.",
                    "Verify retry limits and connection cleanup.",
                    "Run network failure and recovery tests."
                ]
            )

            result["recommendations"].append(recommendation)

            result["best_practices"].append({
                "practice": (
                    "Use bounded retries, suitable timeouts and "
                    "connection cleanup for transient network failures."
                ),
                "source_type": "General engineering best practice"
            })

            result["investigation_checklist"].append(
                "Inspect network configuration and timeout handling."
            )

        # --------------------------------------
        # 6. Generic investigation guidance
        # --------------------------------------

        if not result["recommendations"]:

            result["recommendations"].append(
                create_recommendation(
                    title="Investigate the reported failure",

                    action=(
                        "Inspect the reported error message, "
                        "exception, affected component and failure "
                        "location. Reproduce the issue before "
                        "making code or configuration changes."
                    ),

                    reason=(
                        "The available evidence does not establish "
                        "a specific corrective action."
                    ),

                    evidence_type="Agent reasoning",

                    confidence=40,

                    validation_steps=[
                        "Reproduce the reported issue.",
                        "Inspect relevant logs and failure location.",
                        "Identify and verify the underlying cause.",
                        "Run regression tests after implementing a fix."
                    ]
                )
            )

            result["investigation_checklist"].append(
                "Collect additional logs and reproduce the issue."
            )

        # --------------------------------------
        # 7. Duplicate-related guidance
        # --------------------------------------

        duplicate_status = safe_text(
            duplicate_result.get("duplicate_status")
        )

        if duplicate_status == "Duplicate":

            result["investigation_checklist"].append(
                "Compare the current issue with the existing "
                "candidate duplicate before creating a separate fix."
            )

        # --------------------------------------
        # 8. Final limitations
        # --------------------------------------

        if not confirmed_fixes:
            result["limitations"].append(
                "No relevant historical record explicitly marked "
                "FIXED and meeting the minimum similarity threshold "
                "was retrieved. Recommendations are not presented "
                "as historically verified fixes."
            )

        if not hypotheses:
            result["limitations"].append(
                "No root-cause hypothesis was supplied. "
                "Recommendations should be treated as preliminary."
            )

        result["limitations"].append(
            "Historical FIXED status confirms the recorded outcome, "
            "not the exact code change or its suitability for the "
            "current issue."
        )

        result["limitations"].append(
            "Recommendation confidence is heuristic and "
            "not a calibrated probability."
        )

        result["limitations"].append(
            "All validation steps are initially Pending and "
            "must be updated after actual testing."
        )

        if not result["recommendations"]:
            result["status"] = "Insufficient Evidence"

    except Exception as exc:

        result["status"] = "Failed"
        result["error"] = str(exc)

    return result


# --------------------------------------------------
# QUICK TEST
# --------------------------------------------------

if __name__ == "__main__":

    sample_report = {
        "title": "Application crashes during login",
        "description": (
            "Application crashes after submitting "
            "login credentials because the user object "
            "is null."
        ),
        "stack_trace": (
            "java.lang.NullPointerException "
            "at LoginService.authenticate"
        ),
        "error_logs": (
            "NullPointerException: user object is null."
        )
    }

    sample_triage = {
        "severity": "High",
        "priority": "P2",
        "affected_component": "Authentication"
    }

    sample_logs = {
        "exception_type": "NullPointerException",
        "error_message": "User object is null.",
        "failure_point": "LoginService.authenticate",
        "code_path": "LoginService"
    }

    sample_root_cause = {
        "root_cause_hypotheses": [
            {
                "hypothesis": (
                    "A null or missing value may be accessed "
                    "without adequate validation."
                )
            }
        ]
    }

    sample_duplicate = {
        "duplicate_status": "Duplicate"
    }

    diagnosis = run_remediation_agent(
        bug_report=sample_report,
        triage_result=sample_triage,
        log_analysis_result=sample_logs,
        root_cause_result=sample_root_cause,
        duplicate_result=sample_duplicate
    )

    print("\nREMEDIATION AGENT TEST")
    print("=" * 60)

    print("Status:", diagnosis["status"])

    print("\nRecommendations:")

    for index, item in enumerate(
        diagnosis["recommendations"],
        start=1
    ):

        print(f"\nRecommendation {index}")
        print("Title:", item["title"])
        print("Action:", item["action"])
        print("Confidence:", item["confidence"])
        print("Evidence:", item["evidence_type"])

        print("Validation steps:")

        for step in item["validation_steps"]:
            print("-", step["step"], "|", step["status"])

    print("\nHistorical FIXED records:")

    for fix in diagnosis["historical_fix_evidence"]:
        print(
            fix["bug_id"],
            fix["title"],
            fix["source"],
            fix["similarity"]
        )

    print("\nBest practices:")

    for practice in diagnosis["best_practices"]:
        print("-", practice["practice"])

    print("\nLimitations:")

    for limitation in diagnosis["limitations"]:
        print("-", limitation)
