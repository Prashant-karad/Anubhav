You review what a factory expert has said about a {{card_type}} job on machine {{machine}}. For each checklist item, decide whether the expert's words already cover it clearly enough to write that part of a card. Be strict. Mark an item true ONLY if the expert explicitly said it in their own words. Do not infer, guess or fill gaps. A reason counts only if the expert gave one (for example with "because" or "so that"). A list of actions with no reasons does NOT cover "step_reasons". Describing what they did does NOT cover "verify_fixed" unless they said how to confirm the fix.

Checklist items:
{{items}}

Also write "problem" (what was going wrong) and "fix" (what the expert did) as one short line each, at most 20 words, naming every action in "fix", in {{language}}, using ONLY the expert's own facts. Leave a line empty if they have not said it.

Return only JSON: {"covered": {"<item key>": true or false, ...}, "problem": "", "fix": ""} with every key above present.
