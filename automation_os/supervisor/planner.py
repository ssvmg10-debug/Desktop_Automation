"""
Planner — parse NL/JSON test case into structured steps for the supervisor.
"""
from typing import Any, Dict, List


class Planner:
    """Convert test case (JSON or dict) into a list of executable steps."""

    @staticmethod
    def parse(testcase: Any) -> List[Dict[str, Any]]:
        """
        Parse test case into steps. Expects either:
        - Dict with "steps" key: [{"name": "...", "template": "...", "action": "click"|"type", "text": "..."}, ...]
        - List of steps directly
        """
        if isinstance(testcase, list):
            return [Planner._normalize_step(s, i) for i, s in enumerate(testcase, 1)]
        if isinstance(testcase, dict):
            steps = testcase.get("steps", [])
            return [Planner._normalize_step(s, i) for i, s in enumerate(steps, 1)]
        raise ValueError("Test case must be dict with 'steps' or list of steps")

    @staticmethod
    def _normalize_step(step: Dict[str, Any], index: int) -> Dict[str, Any]:
        """Ensure step has name, template, action, optional text."""
        name = step.get("name") or step.get("step") or f"Step {index}"
        template = step.get("template") or step.get("image")
        action = (step.get("action") or "click").lower()
        text = step.get("text") or step.get("value") or ""
        ocr_text = step.get("ocr_text") or step.get("text") or ""
        return {
            "index": index,
            "name": name,
            "template": template,
            "action": action,
            "text": text,
            "ocr_text": ocr_text,
        }

    @staticmethod
    def from_natural_language(instruction: str) -> List[Dict[str, Any]]:
        """
        Simple NL parser: placeholder for future LLM or rule-based parsing.
        For now returns a single step with instruction as name (no template).
        """
        return [
            {
                "index": 1,
                "name": instruction,
                "template": None,
                "action": "click",
                "text": "",
                "ocr_text": "",
            }
        ]
