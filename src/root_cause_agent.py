
try:
    from src.semantic_retrieval import retrieve_related_defects

except ModuleNotFoundError:
    from semantic_retrieval import retrieve_related_defects
def safe_text(value):
    """Convert valid values to readable text."""
    if value is None:
        return ""

    text = str(value).strip()

    if text.lower() in {"none", "null", "nan", "unknown"}:
        return ""

    return text


def run_root_cause_agent(
    bug_report,
    triage_result=None,
    log_analysis_result=None,
    top_k=5
):
    """
    Identify probable root causes using:
    1. Current bug report
    2. M2 triage findings
    3. M2 log analysis findings
    4. Historical defect retrieval

    Confidence is a heuristic score, not a
    calibrated probability.
    """

    result = {
        "agent": "Root Cause Agent",
        "status": "Completed",
        "root_cause_hypotheses": [],
        "retrieved_defects": [],
        "current_evidence": [],
        "limitations": []
    }

    try:
        triage_result = triage_result or {}
        log_analysis_result = log_analysis_result or {}

        # --------------------------------------
        # 1. Collect current report evidence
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

        component = (
            safe_text(triage_result.get("affected_component"))
            or safe_text(bug_report.get("affected_component"))
            or safe_text(bug_report.get("component"))
        )

        severity = safe_text(
            triage_result.get("severity")
        )

        if exception_type:
            result["current_evidence"].append({
                "type": "exception",
                "value": exception_type,
                "source": "Log Analysis Agent"
            })

        if error_message:
            result["current_evidence"].append({
                "type": "error_message",
                "value": error_message,
                "source": "Log Analysis Agent"
            })

        if failure_point:
            result["current_evidence"].append({
                "type": "failure_point",
                "value": failure_point,
                "source": "Log Analysis Agent"
            })

        if code_path:
            result["current_evidence"].append({
                "type": "code_path",
                "value": code_path,
                "source": "Log Analysis Agent"
            })

        if component:
            result["current_evidence"].append({
                "type": "affected_component",
                "value": component,
                "source": "Triage Agent or Bug Report"
            })

        if severity:
            result["current_evidence"].append({
                "type": "severity",
                "value": severity,
                "source": "Triage Agent"
            })

        # --------------------------------------
        # 2. Retrieve historical defects
        # --------------------------------------

        matches = retrieve_related_defects(
            bug_report=bug_report,
            triage=triage_result,
            log_analysis=log_analysis_result,
            top_k=top_k
        )

        result["retrieved_defects"] = matches

        # --------------------------------------
        # 3. Generate root-cause hypotheses
        # --------------------------------------

        hypotheses = []

        # Hypothesis: Null reference or missing validation
        null_signals = [
            "nullpointer",
            "null pointer",
            "none type",
            "object reference",
            "cannot read properties of null",
            "undefined"
        ]

        combined_logs = (
            exception_type + " " + error_message
        ).lower()

        null_detected = any(
            signal in combined_logs
            for signal in null_signals
        )

        if null_detected:
            hypotheses.append({
                "hypothesis": (
                    "A null or missing value may be accessed "
                    "without adequate validation."
                ),
                "confidence": 85,
                "confidence_basis": (
                    "A null-related exception or error signal "
                    "was detected in the current log findings."
                ),
                "supporting_evidence": [
                    {
                        "type": "current_evidence",
                        "source": "Log Analysis Agent",
                        "value": combined_logs
                    }
                ],
                "historical_support": [
                    {
                        "bug_id": match.get("bug_id"),
                        "title": match.get("title"),
                        "similarity": match.get("similarity"),
                        "resolution": match.get("resolution"),
                        "source": match.get("source"),
                        "source_url": match.get("source_url")
                    }
                    for match in matches
                    if (
                        match.get("similarity", 0) >= 0.30
                        and (
                            "null" in safe_text(
                                match.get("title")
                            ).lower()
                            or "null" in safe_text(
                                match.get("document")
                            ).lower()
                        )
                    )
                ],
                "evidence_type": "current evidence + historical retrieval"
            })

        # Hypothesis: Network or timeout failure
        network_signals = [
            "timeout",
            "connection refused",
            "connection reset",
            "socketexception",
            "unknownhost",
            "dns"
        ]

        network_detected = any(
            signal in combined_logs
            for signal in network_signals
        )

        if network_detected:
            hypotheses.append({
                "hypothesis": (
                    "A network communication failure or "
                    "timeout may be interrupting the operation."
                ),
                "confidence": 80,
                "confidence_basis": (
                    "A network-related exception or error "
                    "signal was detected."
                ),
                "supporting_evidence": [
                    {
                        "type": "current_evidence",
                        "source": "Log Analysis Agent",
                        "value": combined_logs
                    }
                ],
                "historical_support": [
                    {
                        "bug_id": match.get("bug_id"),
                        "title": match.get("title"),
                        "similarity": match.get("similarity"),
                        "resolution": match.get("resolution"),
                        "source": match.get("source"),
                        "source_url": match.get("source_url")
                    }
                    for match in matches
                    if (
                        match.get("similarity", 0) >= 0.30
                        and any(
                            signal in (
                                safe_text(match.get("title"))
                                + " "
                                + safe_text(match.get("document"))
                            ).lower()
                            for signal in network_signals
                        )
                    )
                ],
                "evidence_type": "current evidence + historical retrieval"
            })

        # --------------------------------------
        # 4. Use historical evidence cautiously
        # --------------------------------------

        if not hypotheses:

            relevant_matches = [
                match for match in matches
                if match.get("similarity", 0) >= 0.50
            ]

            if relevant_matches:

                best_match = relevant_matches[0]

                hypotheses.append({
                    "hypothesis": (
                        "The current issue may share characteristics "
                        "with a previously reported defect: "
                        + safe_text(best_match.get("title"))
                    ),
                    "confidence": 50,
                    "confidence_basis": (
                        "Based on semantic similarity only. "
                        "The root cause has not been independently "
                        "confirmed from current logs."
                    ),
                    "supporting_evidence": [
                        {
                            "type": "historical_evidence",
                            "bug_id": best_match.get("bug_id"),
                            "title": best_match.get("title"),
                            "similarity": best_match.get("similarity"),
                            "source": best_match.get("source"),
                            "source_url": best_match.get("source_url")
                        }
                    ],
                    "historical_support": [],
                    "evidence_type": "historical retrieval only"
                })

        # --------------------------------------
        # 5. Final status and limitations
        # --------------------------------------

        if hypotheses:
            result["root_cause_hypotheses"] = hypotheses
        else:
            result["status"] = "Insufficient Evidence"
            result["limitations"].append(
                "No sufficiently strong current error signal "
                "or historical match was available to support "
                "a root-cause hypothesis."
            )

        if not result["current_evidence"]:
            result["limitations"].append(
                "The M2 agents did not provide usable current "
                "evidence for root-cause analysis."
            )

        result["limitations"].append(
            "Confidence scores are heuristic indicators, "
            "not calibrated probabilities."
        )

        result["limitations"].append(
            "Historical similarity does not prove that the "
            "current bug has the same root cause."
        )

    except Exception as exc:

        result["status"] = "Failed"
        result["error"] = str(exc)

        result["limitations"].append(
            "Root Cause Agent could not complete its analysis."
        )

    return result


# ------------------------------------------
# QUICK TEST
# ------------------------------------------

if __name__ == "__main__":

    sample_report = {
        "title": "Application crashes during login",
        "description": (
            "Application crashes after submitting "
            "login credentials."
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

    sample_log_analysis = {
        "exception_type": "NullPointerException",
        "error_message": "User object is null.",
        "failure_point": "LoginService.authenticate",
        "code_path": "LoginService"
    }

    diagnosis = run_root_cause_agent(
        bug_report=sample_report,
        triage_result=sample_triage,
        log_analysis_result=sample_log_analysis
    )

    print("\nROOT CAUSE AGENT TEST")
    print("=" * 60)

    print("Status:", diagnosis["status"])

    for index, hypothesis in enumerate(
        diagnosis["root_cause_hypotheses"],
        start=1
    ):
        print(f"\nHypothesis {index}")
        print("Cause:", hypothesis["hypothesis"])
        print("Confidence:", hypothesis["confidence"])
        print("Basis:", hypothesis["confidence_basis"])

        print("Historical support:")

        for evidence in hypothesis["historical_support"]:
            print(
                evidence.get("bug_id"),
                evidence.get("title"),
                evidence.get("similarity")
            )

    print("\nLimitations:")
    for limitation in diagnosis["limitations"]:
        print("-", limitation)
