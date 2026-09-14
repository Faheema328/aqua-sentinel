import re
from typing import Dict, Any

class NLPComplaintExtractor:
    """
    Explainable Complaint NLP Engine.
    Uses regex pattern rules for fast, deterministic extraction with LLM fallback.
    """
    
    SYMPTOM_PATTERNS = [
        (r"\b(no water|no supply|outage|dry tap|taps dry|water stopped|water hasn't come|not receiving water)\b", "NO_WATER"),
        (r"\b(low pressure|weak flow|trickle|very slow|poor pressure|slow flow)\b", "LOW_PRESSURE"),
        (r"\b(dirty|smelly|muddy|brown water|yellow water|foul smell|contaminated|bad smell|rusty)\b", "CONTAMINATION"),
        (r"\b(leak|burst|broken pipe|gushing|gush|flooding street|pipe burst|water leaking)\b", "BURST_PIPE")
    ]
    
    SCOPE_PATTERNS = [
        (r"\b(whole street|entire street|whole area|entire colony|whole block|neighborhood|all houses|everyone)\b", "ENTIRE_STREET"),
        (r"\b(my house|my home|my tap|single house|flat|apartment)\b", "SINGLE_HOUSE"),
        (r"\b(building|complex|society)\b", "BUILDING_COMPLEX")
    ]
    
    TIME_PATTERNS = [
        (r"\b(since morning|this morning|from morning)\b", "SINCE_MORNING"),
        (r"\b(since yesterday|last night|24 hours)\b", "SINCE_YESTERDAY"),
        (r"\b(for 3 days|few days|past week)\b", "MULTIPLE_DAYS"),
        (r"\b(just now|an hour ago|recently)\b", "RECENT")
    ]

    @classmethod
    def extract(cls, text: str) -> Dict[str, Any]:
        text_lower = text.lower()
        
        # 1. Symptom Extraction
        symptom = "UNKNOWN"
        for pattern, tag in cls.SYMPTOM_PATTERNS:
            if re.search(pattern, text_lower):
                symptom = tag
                break
        if symptom == "UNKNOWN":
            if "water" in text_lower or "tap" in text_lower:
                symptom = "LOW_PRESSURE"
        
        # 2. Scope Extraction
        scope = "STREET"
        for pattern, tag in cls.SCOPE_PATTERNS:
            if re.search(pattern, text_lower):
                scope = tag
                break

        # 3. Time Clue Extraction
        time_clue = "RECENT"
        for pattern, tag in cls.TIME_PATTERNS:
            if re.search(pattern, text_lower):
                time_clue = tag
                break

        return {
            "symptom": symptom,
            "incident_family": "HYDRAULIC_OUTAGE" if symptom in ["NO_WATER", "LOW_PRESSURE"] else "WATER_QUALITY",
            "scope": scope,
            "time_clue": time_clue,
            "extraction_method": "DETERMINISTIC_NLP_RULES"
        }
