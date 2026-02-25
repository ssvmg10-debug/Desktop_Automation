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
        """Ensure step has name, template, action, optional text, ocr_text, ocr_text_variants."""
        name = step.get("name") or step.get("step") or f"Step {index}"
        template = step.get("template") or step.get("image")
        action = (step.get("action") or "click").lower()
        text = step.get("text") or step.get("value") or ""
        ocr_text = step.get("ocr_text") or ""
        out = {
            "index": index,
            "name": name,
            "template": template,
            "action": action,
            "text": text,
            "ocr_text": ocr_text,
        }
        if step.get("ocr_text_variants") is not None:
            out["ocr_text_variants"] = step["ocr_text_variants"]
        if step.get("click_offset") is not None:
            out["click_offset"] = step["click_offset"]
        if step.get("wait_before") is not None:
            out["wait_before"] = step["wait_before"]
        if step.get("search_full_screen") is not None:
            out["search_full_screen"] = step["search_full_screen"]
        if step.get("type_path_to") is not None:
            out["type_path_to"] = step["type_path_to"]
        if step.get("confirm_enter_fallback") is not None:
            out["confirm_enter_fallback"] = step["confirm_enter_fallback"]
        return out

    @staticmethod
    def from_natural_language(instruction: str) -> List[Dict[str, Any]]:
        """
        Convert NL test case into executable steps using LLM Planner when configured.
        Falls back to a single placeholder step if no OPENAI_API_KEY / Azure config.
        """
        try:
            from automation_os.agents.llm_planner import plan_from_natural_language
            raw_steps = plan_from_natural_language(instruction)
            return [Planner._normalize_step(s, i) for i, s in enumerate(raw_steps, 1)]
        except Exception:
            # No LLM config or LLM failed: return single non-executable step so caller can detect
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
