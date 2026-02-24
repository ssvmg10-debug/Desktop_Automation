"""
Desktop Automation OS — main entrypoint.
Run from project root: python -m automation_os.main
Or with test case path: python -m automation_os.main path/to/testcase.json
"""
import json
import sys
from pathlib import Path

# Ensure package root is on path when run as script
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from automation_os.supervisor.supervisor_agent import SupervisorAgent
from automation_os.utils.logger import get_logger

logger = get_logger(__name__)

# Default paths relative to project root
PROJECT_ROOT = _ROOT
TEMPLATES_DIR = PROJECT_ROOT / "automation_os" / "templates"
REPORTS_DIR = PROJECT_ROOT / "reports"


def load_testcase(path: str) -> dict:
    """Load JSON test case from file."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def get_example_testcase() -> dict:
    """Example test case: Click New, type flow name, Click Create."""
    return {
        "id": "TC_001",
        "name": "Ginger — New flow",
        "steps": [
            {"name": "Click New", "template": "new_button.png", "action": "click"},
            {
                "name": "Type Flow Name",
                "template": "flow_name_field.png",
                "action": "type",
                "text": "MyFlow",
            },
            {"name": "Click Create", "template": "create_button.png", "action": "click"},
        ],
    }


def main() -> None:
    if len(sys.argv) > 1:
        testcase_path = Path(sys.argv[1])
        if testcase_path.exists():
            testcase = load_testcase(str(testcase_path))
            testcase_id = testcase.get("id", "TC_001")
        else:
            logger.warning("File not found: %s; using example test case", testcase_path)
            testcase = get_example_testcase()
            testcase_id = "TC_001"
    else:
        testcase = get_example_testcase()
        testcase_id = "TC_001"

    supervisor = SupervisorAgent(
        templates_dir=str(TEMPLATES_DIR),
        reports_dir=str(REPORTS_DIR),
        vision_threshold=0.85,
    )

    logger.info("Running test case: %s", testcase_id)
    result = supervisor.run(testcase, testcase_id=testcase_id)

    # Outputs
    print("\n" + "=" * 60)
    print("HUMAN-READABLE LOG")
    print("=" * 60)
    print(result["human_log"])

    print("\n" + "=" * 60)
    print("JSON RESULT (summary)")
    print("=" * 60)
    print(json.dumps({
        "testcase_id": result["testcase_id"],
        "status": result["status"],
        "script_file": result["script_file"],
        "steps": [{"step": r.get("step"), "status": r.get("status")} for r in result["steps"]],
    }, indent=2))

    print("\n" + "=" * 60)
    print("AUTOMATION SCRIPT SAVED TO:", result["script_file"])
    print("=" * 60)
    print(result["automation_script"])

    sys.exit(0 if result["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
