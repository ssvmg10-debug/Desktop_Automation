"""
Run a test from natural language: NL → LLM plan → Supervisor execution.
Usage:
  python scripts/run_nl_test.py "Go to Ginger. Click solution dropdown. Click Create new solution."
  echo "Click OK" | python scripts/run_nl_test.py
Requires: .env with AZURE_API_KEY/AZURE_ENDPOINT or OPENAI_API_KEY.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

def main():
    if len(sys.argv) > 1:
        nl = " ".join(sys.argv[1:])
    else:
        nl = sys.stdin.read().strip()
    if not nl:
        print("Usage: run_nl_test.py <nl_instructions> or pipe instructions via stdin", file=sys.stderr)
        sys.exit(1)

    try:
        from automation_os.agents.llm_planner import plan_from_natural_language
        steps = plan_from_natural_language(nl)
    except RuntimeError as e:
        print(f"LLM not configured or failed: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Plan failed: {e}", file=sys.stderr)
        sys.exit(1)

    print(f"Planned {len(steps)} steps:")
    for i, s in enumerate(steps, 1):
        print(f"  {i}. {s.get('name')} [{s.get('action')}] ocr_text={s.get('ocr_text')!r}")

    testcase = {"id": "NL_run", "name": "NL test case", "steps": steps}
    from automation_os.supervisor.supervisor_agent import SupervisorAgent
    try:
        from backend.config import TEMPLATES_DIR, REPORTS_DIR, SIKULIX_JAR_PATH
        from backend.services.settings_store import load_settings
    except Exception:
        TEMPLATES_DIR = ROOT / "automation_os" / "templates"
        REPORTS_DIR = ROOT / "reports"
        SIKULIX_JAR_PATH = None
        load_settings = lambda: {}

    try:
        settings = load_settings()
        sikulix_jar = (settings or {}).get("sikulix_jar_path") or SIKULIX_JAR_PATH
    except Exception:
        sikulix_jar = None

    supervisor = SupervisorAgent(
        templates_dir=str(TEMPLATES_DIR),
        reports_dir=str(REPORTS_DIR),
        vision_threshold=0.85,
        use_airtest=True,
        use_sikulix=True,
        sikulix_jar_path=sikulix_jar or None,
        airtest_threshold=0.75,
    )
    result = supervisor.run(testcase, testcase_id="NL_run")
    print("\n" + (result.get("human_log") or ""))
    print(f"\nStatus: {result.get('status')}. Script: {result.get('script_file')}")
    sys.exit(0 if result.get("status") == "passed" else 1)

if __name__ == "__main__":
    main()
