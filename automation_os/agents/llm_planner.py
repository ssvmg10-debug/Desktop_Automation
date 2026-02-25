"""
LLM Planning Agent — converts natural language test instructions into structured steps.
Supports OpenAI and Azure OpenAI. Uses template/OCR locators for the Supervisor.
"""
import json
import os
import re
from typing import Any, Dict, List, Optional

# Load .env if present (backend or runner may have already set env)
try:
    from pathlib import Path
    from dotenv import load_dotenv
    load_dotenv()
    # Also try project root (parent of automation_os)
    _root = Path(__file__).resolve().parents[2]
    load_dotenv(_root / ".env")
except ImportError:
    pass

# Schema for one step (matches Supervisor / Planner expectations)
STEP_SCHEMA = """
Each step must be a JSON object with:
- "name": string (short step description)
- "template": string — use "ocr_only.png" when locating by text/OCR (no image template)
- "action": "click" or "type"
- "text": string (only for action "type" — the value to type)
- "ocr_text": string — exact or partial UI label to find (e.g. "Please Load Solution", "Create new solution", "OK")
- "ocr_text_variants": optional array of strings — alternate labels (e.g. ["Solution Name", "Name"] for a "Solution name" field)
- "click_offset": optional [padding_right, dy] — for dropdowns: OCR finds the label, then click is placed at text_right_edge + padding_right (e.g. [60, 0] = 60px right of "Please Load Solution"). Use 50-100 for dropdown arrows.
- "wait_before": optional number — seconds to wait before this step (e.g. 1.5 for UI stability after app load).
"""

SYSTEM_PROMPT = f"""You are a test automation planner. Convert natural language test instructions into a JSON array of executable steps for a desktop UI automation system.

Rules:
1. Output ONLY a valid JSON array of step objects. No markdown, no explanation outside the JSON.
2. For every step that interacts with UI (click, type), set "template" to "ocr_only.png" and provide "ocr_text" with the visible label/text to find (e.g. button text, field label, menu item).
3. For "type" steps: set "action" to "type", "text" to the value to type, and "ocr_text" to the label of the field or a nearby label.
4. Add "ocr_text_variants" when the UI might show alternate text (e.g. "Solution Name" or "Name" for a solution name field).
5. One logical user action = one step. Preserve order. For "Browse ... to Desktop" use TWO steps: first ocr_text "Browse" (click), then ocr_text "Desktop" (click to select folder). For Browse buttons that may show "Browse..." or "Browse >>", add ocr_text_variants: ["Browse...", "Browse >>"].
6. Use short, exact UI labels for ocr_text (e.g. "Browse", "OK", "Desktop") — buttons rarely show long phrases. Add ocr_text_variants for common variants (e.g. "Browse...", "OK", "Cancel").
7. Step "name" should be a short human-readable description.

{STEP_SCHEMA}

Example input: "Click on solution selection dropdown beside please load solution" (click the arrow to the right of the text, not the text)
Example step: {{"name": "Click solution selection dropdown (down arrow)", "template": "ocr_only.png", "action": "click", "ocr_text": "Please Load Solution", "click_offset": [60, 0], "wait_before": 1.5}}

Example input: "Enter solution name as Test3"
Example step: {{"name": "Enter solution name as Test3", "template": "ocr_only.png", "action": "type", "text": "Test3", "ocr_text": "Solution name", "ocr_text_variants": ["Solution Name", "Name"]}}
"""


def _get_client_config() -> Optional[Dict[str, Any]]:
    """Determine OpenAI vs Azure and return config for openai client."""
    # Azure OpenAI
    azure_key = os.environ.get("AZURE_API_KEY") or os.environ.get("AZURE_OPENAI_API_KEY")
    azure_endpoint = (os.environ.get("AZURE_ENDPOINT") or "").rstrip("/")
    azure_deployment = os.environ.get("AZURE_DEPLOYMENT", "gpt-4.1")
    if azure_key and azure_endpoint:
        return {
            "api_type": "azure",
            "api_key": azure_key,
            "azure_endpoint": azure_endpoint,
            "api_version": os.environ.get("AZURE_API_VERSION", "2024-02-01"),
            "model": azure_deployment,
        }
    # Standard OpenAI
    openai_key = os.environ.get("OPENAI_API_KEY")
    if openai_key:
        return {
            "api_type": "openai",
            "api_key": openai_key,
            "model": os.environ.get("OPENAI_MODEL", "gpt-4o"),
        }
    return None


def _extract_json_array(text: str) -> List[Dict[str, Any]]:
    """Extract a JSON array from LLM response (may be wrapped in markdown)."""
    text = text.strip()
    # Remove markdown code block if present
    if "```json" in text:
        text = re.sub(r"^.*?```json\s*", "", text, flags=re.DOTALL)
        text = re.sub(r"```\s*$", "", text, flags=re.DOTALL)
    elif "```" in text:
        text = re.sub(r"^.*?```\s*", "", text, flags=re.DOTALL)
        text = re.sub(r"```\s*$", "", text, flags=re.DOTALL)
    text = text.strip()
    data = json.loads(text)
    if not isinstance(data, list):
        data = [data]
    return data


def plan_from_natural_language(nl_instructions: str) -> List[Dict[str, Any]]:
    """
    Convert natural language test case into structured steps using an LLM.
    Returns a list of step dicts: name, template, action, text, ocr_text, ocr_text_variants.
    Raises RuntimeError if no API key is configured or LLM call fails.
    """
    config = _get_client_config()
    if not config:
        raise RuntimeError(
            "LLM Planner requires OPENAI_API_KEY or Azure (AZURE_API_KEY + AZURE_ENDPOINT). "
            "Set in .env or environment."
        )

    try:
        from openai import AzureOpenAI, OpenAI
    except ImportError:
        raise RuntimeError("LLM Planner requires openai package. Install with: pip install openai")

    if config.get("api_type") == "azure":
        client = AzureOpenAI(
            api_key=config["api_key"],
            api_version=config["api_version"],
            azure_endpoint=config["azure_endpoint"],
        )
        model = config["model"]
    else:
        client = OpenAI(api_key=config["api_key"])
        model = config["model"]

    user_content = f"""Convert the following natural language test case into a JSON array of steps. Output only the JSON array.

Natural language test case:
---
{nl_instructions}
---
"""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=float(os.environ.get("AZURE_OPENAI_TEMPERATURE", os.environ.get("OPENAI_TEMPERATURE", "0.1"))),
    )
    raw = response.choices[0].message.content or "[]"
    steps = _extract_json_array(raw)
    # Normalize: ensure required keys, use ocr_only.png when ocr_text present and template missing
    out = []
    for i, s in enumerate(steps, 1):
        if not isinstance(s, dict):
            continue
        name = s.get("name") or s.get("step_name") or f"Step {i}"
        template = s.get("template") or s.get("image")
        if (s.get("ocr_text") or s.get("locator", {}).get("value")) and not template:
            template = "ocr_only.png"
        action = (s.get("action") or "click").lower()
        text = s.get("text") or s.get("value") or ""
        ocr_text = s.get("ocr_text") or (s.get("locator") or {}).get("value") or ""
        if not ocr_text and action == "type":
            ocr_text = s.get("field") or ""
        ocr_text_variants = s.get("ocr_text_variants")
        if isinstance(ocr_text_variants, str):
            ocr_text_variants = [ocr_text_variants]
        # Ensure Browse steps have variants (UI often shows "Browse..." or "Browse >>")
        if (not ocr_text_variants) and ("browse" in (ocr_text or "").lower() or "browse" in (name or "").lower()):
            ocr_text_variants = ["Browse...", "Browse >>", "..."]
        step = {
            "name": name,
            "template": template or "ocr_only.png",
            "action": action,
            "text": text,
            "ocr_text": ocr_text,
        }
        if ocr_text_variants:
            step["ocr_text_variants"] = list(ocr_text_variants)
        if s.get("wait_before") is not None:
            step["wait_before"] = s["wait_before"]
        if s.get("click_offset") is not None:
            step["click_offset"] = s["click_offset"]
        out.append(step)
    return out
