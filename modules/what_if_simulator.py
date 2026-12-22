import json
import re
from core import store

def _clean_json(raw):
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        raise RuntimeError("The AI model did not return a structured scenario report. Please retry.")
    try:
        return json.loads(raw[start:end+1])
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Could not read the AI scenario report: {exc}") from exc

def _document_context(chunks, limit=10, max_chars=10500):
    # Keep a bounded, representative context to avoid sending an unbounded library to the local model.
    chosen = chunks[:limit]
    parts, used = [], 0
    for c in chosen:
        source = str(c.get("source", "Document"))
        body = str(c.get("text", ""))[:1600]
        block = f"[Source: {source}]\n{body}"
        if used + len(block) > max_chars:
            break
        parts.append(block)
        used += len(block)
    return "\n\n".join(parts)

def analyse(chunks, model=None, scenario_text="", objective="Balanced outcome"):
    if not chunks and not scenario_text.strip():
        raise RuntimeError("Upload at least one document or enter a scenario to analyse.")
    evidence = _document_context(chunks)
    explicit = scenario_text.strip() or "Identify the central decision, plan, proposal or situation described in the supplied documents. If several exist, select the most decision-relevant one and state your selection."
    prompt = f"""
You are a cross-domain decision analyst. Analyse the scenario using the evidence below.
This is NOT restricted to mathematics, finance, retail or business. It may concern any domain,
including education, healthcare operations, software/technology, public policy, research,
logistics, environment, organisational strategy or an unfamiliar domain.

USER SCENARIO / TASK:
{explicit}

DECISION PRIORITY: {objective}

SOURCE DOCUMENT EVIDENCE:
{evidence if evidence else "(No source document supplied; use only the user's scenario.)"}

TASK:
1. Briefly restate the baseline/current scenario and identify the decision being considered.
2. Generate exactly 3 meaningfully different, plausible alternative scenarios. Do not merely change a number unless the domain genuinely requires it.
3. For each alternative explain the specific change from the baseline, likely benefits, risks/trade-offs, expected outcome, feasibility, and confidence.
4. Compare the alternatives and recommend the most suitable option for the stated priority. Explain assumptions and what information is missing.
5. Do not invent facts, measurements, citations, or guaranteed outcomes. Distinguish evidence from assumptions. If the source is insufficient, say so and make cautious conditional analysis.
6. Return valid JSON only, no markdown fences, using exactly this schema:
{{
 "context": "Baseline scenario and decision summary",
 "alternatives": [
  {{
   "name": "Short distinct name",
   "change": "What changes compared with baseline",
   "benefits": ["benefit 1", "benefit 2"],
   "risks": ["risk 1", "risk 2"],
   "outcome": "Likely outcome and conditions",
   "feasibility": "High/Medium/Low with reason",
   "confidence": "High/Medium/Low with reason"
  }}
 ],
 "recommendation": "Compare the three options, recommend one for the stated priority, explain why, state assumptions and validation steps."
}}
Keep the answer concise but substantive. Every alternative must be grounded in the scenario's actual domain.
"""
    raw = store.generate(prompt, model)
    report = _clean_json(raw)
    alternatives = report.get("alternatives")
    if not isinstance(alternatives, list) or len(alternatives) < 2:
        raise RuntimeError("The AI response did not include enough alternative scenarios. Please retry.")
    report["alternatives"] = alternatives[:3]
    report.setdefault("context", "Scenario analysis based on the supplied context.")
    report.setdefault("recommendation", "Compare feasibility, benefits and risks before selecting an option.")
    for alt in report["alternatives"]:
        for key in ("benefits", "risks"):
            if not isinstance(alt.get(key), list):
                alt[key] = [str(alt.get(key, "Not specified"))]
    return report

def to_markdown(report):
    lines = ["# What-if Decision Brief", "", "## Baseline context", report.get("context",""), "", "## Alternative scenarios"]
    for i, alt in enumerate(report.get("alternatives", []), 1):
        lines += [f"### {i}. {alt.get('name','Alternative')}", "", alt.get("change",""), "", "**Potential benefits**"]
        lines += [f"- {x}" for x in alt.get("benefits", [])]
        lines += ["", "**Risks and trade-offs**"]
        lines += [f"- {x}" for x in alt.get("risks", [])]
        lines += ["", f"**Expected outcome:** {alt.get('outcome','')}", f"**Feasibility:** {alt.get('feasibility','')}", f"**Confidence:** {alt.get('confidence','')}", ""]
    lines += ["## Comparative recommendation", report.get("recommendation",""), "", "AI-generated decision support; validate assumptions before acting."]
    return "\n".join(lines)

# Backwards-compatible numeric helper retained for the original calculation tests/demo.
def find_values(text):
    out = {}
    for key, pat in {"price": r"(?:original|selling|list) price", "cost": r"cost price", "discount": r"discount"}.items():
        m = re.search(pat + r"\D{0,15}?([\d,]+(?:\.\d+)?)", text, re.I)
        if m:
            out[key] = float(m.group(1).replace(",", ""))
    return out

def simulate(price, cost, current, alternatives=None):
    from modules.calculation_engine import scenario
    base = scenario(price, cost, current)
    if alternatives is None:
        alternatives = [d for d in (current - 5, current + 5, current + 10) if 0 <= d <= 100]
    rows = []
    for d in [current] + [a for a in alternatives if a != current]:
        s = scenario(price, cost, d)
        s["profit_change"] = round(s["profit"] - base["profit"], 2)
        s["note"] = "Current" if d == current else ("Risk: no profit on each sale" if s["profit"] <= 0 else "Alternative discount; demand impact needs validation")
        rows.append(s)
    return rows
