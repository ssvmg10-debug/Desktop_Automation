"""
Supervisor Agent — orchestrates vision → healing → desktop; captures screenshots; builds script + JSON.
"""
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from automation_os.agents.desktop_agent import DesktopAgent
from automation_os.agents.healing_agent import HealingAgent
from automation_os.agents.vision_agent import VisionAgent
from automation_os.supervisor.context_manager import ContextManager
from automation_os.supervisor.planner import Planner
from automation_os.supervisor.script_builder import ScriptBuilder
from automation_os.utils.logger import get_logger
from automation_os.utils.screen_capture import capture_screen

logger = get_logger(__name__)


class SupervisorAgent:
    """Orchestrates test execution: plan → vision → healing → desktop → log + script."""

    def __init__(
        self,
        templates_dir: Optional[str] = None,
        reports_dir: Optional[str] = None,
        vision_threshold: float = 0.85,
        use_airtest: bool = True,
        use_sikulix: bool = True,
        sikulix_jar_path: Optional[str] = None,
        airtest_threshold: float = 0.75,
    ):
        self.templates_dir = templates_dir
        self.reports_dir = reports_dir or "reports"
        self.vision = VisionAgent(
            default_threshold=vision_threshold,
            templates_dir=templates_dir,
            use_airtest=use_airtest,
            use_sikulix=use_sikulix,
            sikulix_jar_path=sikulix_jar_path,
            airtest_threshold=airtest_threshold,
        )
        self.desktop = DesktopAgent()
        self.healing = HealingAgent(self.vision, lower_threshold=0.70)
        self.script_builder = ScriptBuilder()
        self.planner = Planner()

    def execute_step(
        self,
        step: Dict[str, Any],
        context: ContextManager,
        screen_bgr=None,
    ) -> Dict[str, Any]:
        """
        Execute one step: vision find (or healing) → desktop action → screenshot.
        Returns step result dict and updates script_builder.
        """
        step_index = context.next_step()
        name = step.get("name", f"Step {step_index}")
        template = step.get("template") or step.get("image")
        action = step.get("action", "click").lower()
        text = step.get("text", "")
        ocr_text = step.get("ocr_text", "") or text
        ocr_text_variants = step.get("ocr_text_variants") or []
        click_offset = step.get("click_offset")  # optional [dx, dy]; when bbox present: right-of-text (padding from bbox right edge)
        wait_before = step.get("wait_before", 0)  # optional seconds to wait before step (e.g. 1.5 for Ginger UI stability)
        search_full_screen = step.get("search_full_screen", False)  # e.g. folder picker dialog is a separate window
        type_path_to = step.get("type_path_to")  # e.g. "Desktop" -> Alt+D, type path, Enter (no vision needed)

        # Expand {{USERPROFILE}} in text for type steps
        if text and "{{USERPROFILE}}" in text:
            text = text.replace("{{USERPROFILE}}", os.environ.get("USERPROFILE", "C:\\Users\\Public"))

        if wait_before and wait_before > 0:
            time.sleep(float(wait_before))
            # Fresh capture after wait so we see dialogs that just opened
            screen_bgr = capture_screen()

        if screen_bgr is None:
            screen_bgr = capture_screen()

        before_path = context.screenshot_path(step_index, "before")
        capture_screen(save_path=before_path)

        # Keyboard-only: type path in folder dialog (e.g. type_path_to "Desktop" -> Alt+D, type path, Enter)
        if type_path_to:
            try:
                userprofile = os.environ.get("USERPROFILE", "C:\\Users\\Public")
                path_map = {"desktop": userprofile + "\\Desktop", "documents": userprofile + "\\Documents"}
                path = path_map.get(type_path_to.strip().lower()) or (userprofile + "\\" + type_path_to.strip())
                self.desktop.hotkey("alt", "d")
                time.sleep(0.5)
                self.desktop.type_text(path, interval=0.02)
                time.sleep(0.2)
                self.desktop.hotkey("enter")
                time.sleep(0.5)
                after_path = context.screenshot_path(step_index, "after")
                capture_screen(save_path=after_path)
                logger.info("Step %s: %s — type_path_to %s", step_index, name, type_path_to)
                return {"step": name, "index": step_index, "template": None, "confidence": 1.0, "coords": None, "before": str(before_path), "after": str(after_path), "status": "passed"}
            except Exception as e:
                logger.exception("Step %s type_path_to failed: %s", name, e)
                after_path = context.screenshot_path(step_index, "after")
                capture_screen(save_path=after_path)
                return {"step": name, "index": step_index, "template": None, "confidence": None, "before": str(before_path), "after": str(after_path), "status": "failed", "message": str(e)}

        # Restrict search to target window only (e.g. Ginger) — unless step needs full screen (e.g. folder dialog)
        rect = None if search_full_screen else getattr(self, "_target_window_rect", None)
        if rect is not None and len(rect) == 4:
            left, top, right, bottom = rect
            # Crop to window so vision/OCR only see the target app
            try:
                search_bgr = screen_bgr[int(top):int(bottom), int(left):int(right)].copy()
            except Exception:
                search_bgr = screen_bgr
                left = top = 0
        else:
            search_bgr = screen_bgr
            left = top = 0

        # No template: e.g. type-only or NL step without image
        if not template:
            result = {
                "step": name,
                "index": step_index,
                "template": None,
                "confidence": None,
                "before": str(before_path),
                "after": None,
                "status": "skipped",
                "message": "No template provided",
            }
            logger.warning("Step '%s' has no template; skipping vision/action", name)
            return result

        # Vision lookup (only inside search_bgr = target window when rect set)
        match = self.vision.find(template, screen_bgr=search_bgr)
        if not match:
            match = self.healing.recover(
                template,
                ocr_text=ocr_text or None,
                screen_bgr=search_bgr,
                ocr_text_variants=ocr_text_variants,
            )

        if not match:
            # Optional: after type_path_to, dialog may accept Enter to confirm
            if step.get("confirm_enter_fallback"):
                try:
                    self.desktop.hotkey("enter")
                    time.sleep(0.5)
                    after_path = context.screenshot_path(step_index, "after")
                    capture_screen(save_path=after_path)
                    logger.info("Step %s: %s — confirm_enter_fallback (sent Enter)", step_index, name)
                    return {"step": name, "index": step_index, "template": template, "confidence": 0.9, "coords": None, "before": str(before_path), "after": str(after_path), "status": "passed"}
                except Exception as e:
                    logger.warning("confirm_enter_fallback failed: %s", e)
            after_path = context.screenshot_path(step_index, "after")
            capture_screen(save_path=after_path)
            result = {
                "step": name,
                "index": step_index,
                "template": template,
                "confidence": None,
                "before": str(before_path),
                "after": str(after_path),
                "status": "failed",
                "message": "Element not found",
            }
            logger.error("Step '%s' failed: element not found for %s", name, template)
            return result

        confidence = match.get("confidence", 0)
        # Text-anchor relative click: when we have OCR bbox and click_offset, click to the RIGHT of text (reliable for dropdown arrows)
        bbox = match.get("bbox")
        if bbox and len(bbox) == 4 and click_offset and len(click_offset) >= 1:
            bx, by, bw, bh = bbox
            padding = int(click_offset[0])  # pixels right of text right edge (e.g. 50-100 for dropdown arrow)
            vert = int(click_offset[1]) if len(click_offset) >= 2 else 0
            x = bx + bw + padding
            y = by + bh // 2 + vert
        else:
            x, y = match["coords"]
            if click_offset and len(click_offset) >= 2:
                x = x + int(click_offset[0])
                y = y + int(click_offset[1])
        # Coords from search_bgr are in crop space; convert to screen when we restricted to target window
        if rect is not None and len(rect) == 4:
            left, top, right, bottom = rect
            x, y = int(left) + x, int(top) + y

        # Only click inside target window (e.g. Ginger) — skip when step uses full screen (e.g. folder dialog)
        rect_check = None if search_full_screen else getattr(self, "_target_window_rect", None)
        if rect_check is not None and len(rect_check) == 4:
            left, top, right, bottom = rect_check
            if not (left <= x <= right and top <= y <= bottom):
                after_path = context.screenshot_path(step_index, "after")
                capture_screen(save_path=after_path)
                logger.error(
                    "Step '%s' rejected: click (%s, %s) outside target window rect %s",
                    name, x, y, rect_check,
                )
                return {
                    "step": name,
                    "index": step_index,
                    "template": template,
                    "confidence": confidence,
                    "coords": (x, y),
                    "before": str(before_path),
                    "after": str(after_path),
                    "status": "failed",
                    "message": "Element outside target window (click rejected to avoid random actions)",
                }

        # Script lines
        self.script_builder.add(f"vision.match('{template}')")
        if action == "type" and text:
            self.desktop.click(x, y)
            self.desktop.type_text(text)
            self.script_builder.add(f"desktop.click({x}, {y})")
            self.script_builder.add(f"desktop.type_text({repr(text)})")
        else:
            self.desktop.click(x, y)
            self.script_builder.add(f"desktop.click({x}, {y})")

        after_path = context.screenshot_path(step_index, "after")
        capture_screen(save_path=after_path)

        result = {
            "step": name,
            "index": step_index,
            "template": template,
            "confidence": confidence,
            "coords": (x, y),
            "before": str(before_path),
            "after": str(after_path),
            "status": "passed",
        }
        logger.info(
            "Step %s: %s — confidence %.2f, clicked at (%s, %s)",
            step_index, name, confidence, x, y,
        )
        return result

    def run(
        self,
        testcase: Any,
        testcase_id: Optional[str] = None,
        before_step_callback: Optional[Any] = None,
        target_window_rect: Optional[tuple] = None,
    ) -> Dict[str, Any]:
        """
        Run full test case. testcase: dict with "steps" or list of steps.
        before_step_callback: optional callable run before each step (e.g. bring target app to foreground).
        target_window_rect: optional (left, top, right, bottom); if set, only allow clicks inside this rect (stops random actions elsewhere).
        Returns dict with results, script (string), script_file path, and human_log.
        """
        steps = self.planner.parse(testcase)
        tid = testcase_id or (testcase.get("id") if isinstance(testcase, dict) else None) or "TC_001"
        context = ContextManager(testcase_id=tid, reports_dir=self.reports_dir)
        self.script_builder.clear()
        self._target_window_rect = target_window_rect

        results: List[Dict[str, Any]] = []
        screen_bgr = capture_screen()

        for step in steps:
            try:
                if callable(before_step_callback):
                    before_step_callback()
                    time.sleep(0.5)
                res = self.execute_step(step, context, screen_bgr=screen_bgr)
                results.append(res)
                if res.get("status") == "failed":
                    break
                # Wait for dialogs/menus to open before next step
                time.sleep(1.2)
                screen_bgr = capture_screen()
            except Exception as e:
                logger.exception("Step failed with exception: %s", e)
                results.append({
                    "step": step.get("name", "Unknown"),
                    "index": context.step_index,
                    "status": "failed",
                    "message": str(e),
                })
                break

        full_script = self.script_builder.generate_script()
        script_path = context.script_output_path()
        Path(script_path).parent.mkdir(parents=True, exist_ok=True)
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(full_script)
        logger.info("Script saved to %s", script_path)

        status = "passed" if all(r.get("status") == "passed" for r in results) else "failed"
        human_log = self._build_human_log(results)

        return {
            "testcase_id": tid,
            "status": status,
            "steps": results,
            "script": self.script_builder.lines.copy(),
            "automation_script": full_script,
            "script_file": str(script_path),
            "human_log": human_log,
        }

    def _build_human_log(self, results: List[Dict[str, Any]]) -> str:
        lines = []
        for r in results:
            lines.append(f"Step {r.get('index', '?')}: {r.get('step', '')}")
            if r.get("confidence") is not None:
                lines.append(f"  Confidence: {r['confidence']:.2f}")
            if r.get("coords"):
                lines.append(f"  Clicked at {r['coords']}")
            if r.get("status"):
                lines.append(f"  Status: {r['status'].upper()}")
            lines.append("")
        return "\n".join(lines).strip()
