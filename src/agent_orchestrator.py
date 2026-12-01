
import sys
from pathlib import Path

# --------------------------------------------------
# PROJECT PATH
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# --------------------------------------------------
# IMPORT ALL FIVE AGENTS
# --------------------------------------------------

from src.triage_agent import run_triage_agent
from src.log_analysis_agent import run_log_analysis_agent
from src.root_cause_agent import run_root_cause_agent
from src.duplicate_detection_agent import run_duplicate_detection_agent
from src.remediation_agent import run_remediation_agent


# --------------------------------------------------
# AGENT ORCHESTRATOR
# --------------------------------------------------

def run_agent_orchestrator(bug_report):
    """
    Coordinate all five BugScope agents.

    Execution order:
    1. Triage
    2. Log Analysis
    3. Root Cause
    4. Duplicate Detection
    5. Remediation

    Each agent has independent error handling.
    """

    result = {
        "bug_report": bug_report,

        "triage": None,
        "log_analysis": None,
        "root_cause": None,
        "duplicate_detection": None,
        "remediation": None,

        "agent_status": {},

        "overall_status": "Completed"
    }

    # --------------------------------------------------
    # 1. TRIAGE AGENT
    # --------------------------------------------------

    try:

        result["triage"] = run_triage_agent(bug_report)

        result["agent_status"]["triage"] = (
            result["triage"].get("status", "Completed")
        )

    except Exception as exc:

        result["agent_status"]["triage"] = "Failed"
        result["agent_status"]["triage_error"] = str(exc)

    # --------------------------------------------------
    # 2. LOG ANALYSIS AGENT
    # --------------------------------------------------

    try:

        result["log_analysis"] = run_log_analysis_agent(
            bug_report
        )

        result["agent_status"]["log_analysis"] = (
            result["log_analysis"].get("status", "Completed")
        )

    except Exception as exc:

        result["agent_status"]["log_analysis"] = "Failed"
        result["agent_status"]["log_analysis_error"] = str(exc)

    # --------------------------------------------------
    # 3. ROOT CAUSE AGENT
    # --------------------------------------------------

    try:

        result["root_cause"] = run_root_cause_agent(
            bug_report=bug_report,
            triage_result=result["triage"],
            log_analysis_result=result["log_analysis"]
        )

        result["agent_status"]["root_cause"] = (
            result["root_cause"].get("status", "Completed")
        )

    except Exception as exc:

        result["agent_status"]["root_cause"] = "Failed"
        result["agent_status"]["root_cause_error"] = str(exc)

    # --------------------------------------------------
    # 4. DUPLICATE DETECTION AGENT
    # --------------------------------------------------

    try:

        result["duplicate_detection"] = (
            run_duplicate_detection_agent(
                bug_report=bug_report,
                triage_result=result["triage"],
                log_analysis_result=result["log_analysis"]
            )
        )

        result["agent_status"]["duplicate_detection"] = (
            result["duplicate_detection"].get(
                "status", "Completed"
            )
        )

    except Exception as exc:

        result["agent_status"]["duplicate_detection"] = "Failed"
        result["agent_status"]["duplicate_detection_error"] = str(exc)

    # --------------------------------------------------
    # 5. REMEDIATION AGENT
    # --------------------------------------------------

    try:

        result["remediation"] = run_remediation_agent(
            bug_report=bug_report,
            triage_result=result["triage"],
            log_analysis_result=result["log_analysis"],
            root_cause_result=result["root_cause"],
            duplicate_result=result["duplicate_detection"]
        )

        result["agent_status"]["remediation"] = (
            result["remediation"].get("status", "Completed")
        )

    except Exception as exc:

        result["agent_status"]["remediation"] = "Failed"
        result["agent_status"]["remediation_error"] = str(exc)

    # --------------------------------------------------
    # 6. OVERALL STATUS
    # --------------------------------------------------

    statuses = list(result["agent_status"].values())

    # Only the five main status values are evaluated.
    agent_names = [
        "triage",
        "log_analysis",
        "root_cause",
        "duplicate_detection",
        "remediation"
    ]

    statuses = [
        result["agent_status"].get(name)
        for name in agent_names
    ]

    if all(status == "Failed" for status in statuses):

        result["overall_status"] = "Failed"

    elif all(status == "Completed" for status in statuses):

        result["overall_status"] = "Completed"

    else:

        result["overall_status"] = "Partial"

    return result


# --------------------------------------------------
# INTEGRATION TEST
# --------------------------------------------------

if __name__ == "__main__":

    sample_report = {
        "title": "Application crashes during login",

        "description": (
            "Users cannot login because the user object "
            "is null during authentication."
        ),

        "stack_trace": """
        java.lang.NullPointerException: User object is null
        at com.example.LoginService.authenticate(LoginService.java:45)
        at com.example.LoginController.login(LoginController.java:22)
        """,

        "error_logs": (
            "Authentication failure during login request. "
            "NullPointerException: User object is null."
        )
    }

    output = run_agent_orchestrator(sample_report)

    print("\nBUGSCOPE FIVE-AGENT ORCHESTRATOR")
    print("=" * 65)

    print("\nOverall status:", output["overall_status"])

    print("\nAGENT EXECUTION STATUS")
    print("-" * 40)

    for agent, status in output["agent_status"].items():
        if not agent.endswith("_error"):
            print(f"{agent}: {status}")

    print("\nTRIAGE FINDINGS")
    print("-" * 40)
    print(output["triage"])

    print("\nLOG ANALYSIS FINDINGS")
    print("-" * 40)
    print(output["log_analysis"])

    print("\nROOT CAUSE FINDINGS")
    print("-" * 40)
    print(output["root_cause"])

    print("\nDUPLICATE DETECTION FINDINGS")
    print("-" * 40)
    print(output["duplicate_detection"])

    print("\nREMEDIATION FINDINGS")
    print("-" * 40)
    print(output["remediation"])
