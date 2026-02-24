"""
SikuliX JAR runner — find template by running SikuliX JAR with a generated Jython script.
Works with sikulixapi-2.0.5-win.jar (recommended) or sikulixide-2.0.5.jar.
Requires Java on PATH. No extra Jython download needed (included in JAR).
"""
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

# Script run by SikuliX (Jython). Args: argv[1]=template path, argv[2]=output JSON path.
SIKULIX_FIND_SCRIPT = r"""
import json
import sys
try:
    from org.sikuli.script import Screen
except Exception:
    from sikuli.Sikuli import Screen
screen = Screen()
result = {"found": False}
if len(sys.argv) >= 3:
    template_path = sys.argv[1]
    output_path = sys.argv[2]
    try:
        m = screen.find(template_path)
        if m:
            result = {"found": True, "x": m.x, "y": m.y, "w": m.w, "h": m.h}
    except Exception as e:
        result["error"] = str(e)
    try:
        with open(output_path, "w") as f:
            json.dump(result, f)
    except Exception:
        pass
"""


def find_with_jar(jar_path: str, template_path: str, similarity: float = 0.8) -> Optional[dict]:
    """
    Run SikuliX JAR with a temporary script to find template on screen.
    Returns dict with coords (center), confidence, bbox or None.
    """
    jar = Path(jar_path)
    if not jar.exists():
        return None
    template = Path(template_path).resolve()
    if not template.exists():
        return None

    with tempfile.TemporaryDirectory(prefix="sikulix_") as tmp:
        script_file = Path(tmp) / "find_template.py"
        script_file.write_text(SIKULIX_FIND_SCRIPT, encoding="utf-8")
        out_file = Path(tmp) / "result.json"
        try:
            # SikuliX: -r script.py --args arg1 arg2 (script receives sys.argv[1], sys.argv[2])
            cmd = ["java", "-jar", str(jar), "-r", str(script_file), "--args", str(template), str(out_file)]
            subprocess.run(
                cmd,
                cwd=tmp,
                capture_output=True,
                text=True,
                timeout=30,
            )
            if not out_file.exists():
                return None
            data = json.loads(out_file.read_text(encoding="utf-8"))
            if not data.get("found"):
                return None
            x, y = data["x"], data["y"]
            w, h = data.get("w", 0), data.get("h", 0)
            return {
                "coords": (x + w // 2, y + h // 2),
                "confidence": similarity,
                "bbox": (x, y, w, h),
            }
        except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError, OSError):
            return None
        except Exception:
            return None
