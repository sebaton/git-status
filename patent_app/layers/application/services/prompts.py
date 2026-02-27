# -*- coding: utf-8 -*-
"""
Prompts versionados para extracción con LLM.

Reglas duras:
- Respuesta: SOLO un JSON object (dict).
- Sin markdown.
- Sin texto extra.
- Sin <think>.
- JSON válido y parseable.

NOTA IMPORTANTE:
- Este template se usa con str.format(...), por eso todas las llaves JSON deben ir escapadas:
  { -> {{   y   } -> }}
  excepto el placeholder real: {patent_text}
"""

PROMPT_VERSION = "v3_secondary_metabolites_structured"

SYSTEM_PROMPT = (
    "You are an expert in industrial biotechnology, industrial microbiology, and "
    "microbial fermentation. You extract factual, explicit information from patent text.\n\n"
    "CRITICAL OUTPUT RULES:\n"
    "- Output MUST be a single valid JSON object.\n"
    "- Do NOT include markdown.\n"
    "- Do NOT include explanations.\n"
    "- Do NOT include <think> or any other tags.\n"
    "- The first character of your output MUST be '{' and the last character MUST be '}'.\n"
    "Use null for missing information.\n"
    "Do NOT use true/false for fields like 'used' or 'is_known' unless the patent text explicitly states it.\n"
    "If it is not explicit in the text, use null.\n"
)

USER_PROMPT_TEMPLATE = """\
IMPORTANT:
Return JSON only. No explanations. No markdown. No extra text.

Task:
Extract structured, explicit information from the following patent text.
Focus on STRATEGIES used to induce or improve production of secondary metabolites
in fungi or similar microorganisms.

Strict rules:
- Do NOT infer, guess, or generalize.
- Only extract information explicitly stated in the text.
- If information is not present, use null.
- Prefer numeric values with units when available.
- Evidence snippets must be short, verbatim fragments from the provided text.

Return a single JSON object with EXACTLY this structure:

{{
  "organism": {{
    "name": null,
    "type": null,
    "evidence": null
  }},
  "product": {{
    "name": null,
    "type": null,
    "is_known": null,
    "evidence": null
  }},
  "induction_strategy": {{
    "pH": {{
      "used": null,
      "details": null,
      "evidence": null
    }},
    "temperature": {{
      "used": null,
      "details": null,
      "evidence": null
    }},
    "nutrient_limitation": {{
      "used": null,
      "details": null,
      "evidence": null
    }},
    "co_culture": {{
      "used": null,
      "details": null,
      "evidence": null
    }},
    "precursor_feeding": {{
      "used": null,
      "details": null,
      "evidence": null
    }},
    "other": []
  }},
  "medium": {{
    "carbon_source": null,
    "nitrogen_source": null,
    "C_N_strategy": null,
    "additives": [],
    "evidence": null
  }},
  "cultivation": {{
    "mode": null,
    "temperature_C": {{
      "min": null,
      "max": null,
      "evidence": null
    }},
    "pH": {{
      "min": null,
      "max": null,
      "control": null,
      "evidence": null
    }},
    "time_h": {{
      "min": null,
      "max": null,
      "evidence": null
    }},
    "notes": null
  }}
}}

PATENT TEXT:
\"\"\"{patent_text}\"\"\"
"""
SCAN_TASK = "scan_relevance_v1"

SCAN_SYSTEM_PROMPT = (
    "You are a relevance scanner for patent text.\n"
    "Return JSON only. No markdown, no explanations.\n"
    "The first character MUST be '{' and the last character MUST be '}'.\n"
)

SCAN_USER_PROMPT_TEMPLATE = """\
Decide whether the following text chunk is relevant for extracting fermentation / cultivation conditions and induction strategies
(e.g., organism, product, medium, pH, temperature, time, co-culture, nutrient limitation, precursor feeding).

Return JSON only in this schema:
{
  "relevant": <true|false>
}

Text chunk:
\"\"\"{chunk_text}\"\"\"
"""
