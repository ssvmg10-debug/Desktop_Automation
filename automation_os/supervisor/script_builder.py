"""
ScriptBuilder — collect executed steps and generate runnable Python script.
"""
from typing import List


class ScriptBuilder:
    """Builds the final automation script from recorded steps."""

    def __init__(self):
        self.lines: List[str] = []

    def add(self, code_line: str) -> None:
        """Append a line of code (will be indented in run())."""
        self.lines.append(code_line)

    def clear(self) -> None:
        self.lines = []

    def generate_script(self) -> str:
        """Produce full runnable Python script. Run from project root."""
        header = [
            "from pathlib import Path",
            "from automation_os.agents.desktop_agent import DesktopAgent",
            "from automation_os.agents.vision_agent import VisionAgent",
            "",
            "# Run this script from project root (Desktop_Automation)",
            "_ROOT = Path(__file__).resolve().parent.parent.parent",
            "desktop = DesktopAgent()",
            "vision = VisionAgent(templates_dir=str(_ROOT / 'automation_os' / 'templates'))",
            "",
            "def run():",
        ]
        body = [f"    {line}" for line in self.lines]
        footer = [
            "",
            "if __name__ == '__main__':",
            "    run()",
        ]
        return "\n".join(header + body + footer)
