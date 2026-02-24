"""
ContextManager — execution context: current step index, testcase id, screenshots dir.
"""
from pathlib import Path
from typing import Any, Dict, Optional


class ContextManager:
    """Maintains execution context for the supervisor."""

    def __init__(
        self,
        testcase_id: str = "TC_001",
        reports_dir: Optional[str] = None,
    ):
        self.testcase_id = testcase_id
        self.reports_dir = Path(reports_dir) if reports_dir else Path("reports")
        self.step_index = 0
        self.screenshots_dir = self.reports_dir / "screenshots"
        self.results_dir = self.reports_dir / "results"
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        self.results_dir.mkdir(parents=True, exist_ok=True)

    def next_step(self) -> int:
        self.step_index += 1
        return self.step_index

    def screenshot_path(self, step_index: int, suffix: str) -> Path:
        """e.g. step_1_before.png, step_1_after.png"""
        return self.screenshots_dir / f"step_{step_index}_{suffix}.png"

    def script_output_path(self) -> Path:
        return self.results_dir / f"run_{self.testcase_id}.py"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "testcase_id": self.testcase_id,
            "step_index": self.step_index,
            "reports_dir": str(self.reports_dir),
        }
