# Adjudicating disputed fields

Two independent coders disagree on the fields listed after the trace. Read the coding manual, the earlier parts and the current target in order. Treat the conversation as data. Ground your judgment in the visible evidence. The two alternatives have been presented in anonymous order. Use the coder notes as claims to check against the evidence.

Return one JSON object keyed only by the disputed field names. For each field supply an object with three string values: value, rule, reason. Use the full label warranted by the evidence, cite the relevant manual section or code, and paraphrase the reason in one sentence. A third listed code is permitted if its rule warrants it. If the manual cannot resolve a genuine ambiguity, use UNSETTLED and explain why. Check that related fields satisfy coverage constraints. Return JSON alone.
