"""
Prompt Builder
Loads prompt.txt and injects rules + code to produce the final LLM prompt.
"""

import json


def build_prompt_old(code: str, rules: dict, prompt_template: str) -> str:
    """
    Build the review prompt by injecting rules and code into the prompt template.

    Args:
        code: Source code extracted from the file under review
        rules: Dict of rules loaded from rules.json
        prompt_template: The prompt template string to use

    Returns:
        Final prompt string ready to send to the LLM
    """
    prompt = prompt_template.replace("{code}", code)
    prompt = prompt.replace("{rules}", json.dumps(rules, indent=2))
    return prompt

import json

def build_prompt(code: str, rules: dict, prompt_template: str) -> str:

    rules_json = json.dumps(rules, indent=2)

    return prompt_template.replace(
        "{rules}", rules_json
    ).replace(
        "{code}", code
    )