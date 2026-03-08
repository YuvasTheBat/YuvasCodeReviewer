"""
ETL Code Review Utility
Reviews .py and .ipynb files against PySpark and Python rules using Claude API.
Outputs a structured JSON report.
"""

import os
import json
import logging
import argparse
from datetime import datetime
from pathlib import Path
#from langchain_openai import AzureOpenAI
from openai import AzureOpenAI
from prompt_builder import build_prompt


from dotenv import load_dotenv

load_dotenv()


import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

#from utils.util import azure_llm_client


#print(azure_llm_client())


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_KEY")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_BASE")
AZURE_OPENAI_DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")
AZURE_OPENAI_VERSION = os.getenv("AZURE_OPENAI_VERSION")
AZURE_EMBEDDING_MODEL = os.getenv("EMBEDDING_DEPOYMENT")

timestamp = datetime.now().isoformat()
timestamp_1 = datetime.now().strftime("%Y%m%d_%H%M%S")


def azure_llm_client():
    print(f"Inside LLM CLIENT FUNCTION *******************************")
    print(f"AZURE_OPENAI_ENDPOINT *******************************: {AZURE_OPENAI_ENDPOINT}")
    print(f"AZURE_OPENAI_DEPLOYMENT *******************************: {AZURE_OPENAI_DEPLOYMENT}")
    print(f"AZURE_OPENAI_VERSION *******************************: {AZURE_OPENAI_VERSION}")
    print(f"AZURE_OPENAI_API_KEY *******************************: {AZURE_OPENAI_API_KEY}")
    llm_client = AzureOpenAI(
        api_key=AZURE_OPENAI_API_KEY,
        api_version=AZURE_OPENAI_VERSION,
        azure_endpoint=AZURE_OPENAI_ENDPOINT,
        azure_deployment=AZURE_OPENAI_DEPLOYMENT,
    )
    return llm_client

def load_rules(rules_path: str = "rules.json") -> dict:
    """Load rules from the rules JSON file."""
    with open(rules_path, "r") as f:
        return json.load(f)


def extract_code_from_file(file_path: str) -> str:
    """
    Extract source code from a .py or .ipynb file.
    For notebooks, concatenates all code cells.
    """
    path = Path(file_path)
    if path.suffix == ".py":
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()

    elif path.suffix == ".ipynb":
        with open(file_path, "r", encoding="utf-8") as f:
            notebook = json.load(f)

        code_cells = []
        for cell in notebook.get("cells", []):
            if cell.get("cell_type") == "code":
                source = "".join(cell.get("source", []))
                code_cells.append(source)

        return "\n\n# --- Next Cell ---\n\n".join(code_cells)

    else:
        raise ValueError(f"Unsupported file type: {path.suffix}. Only .py and .ipynb are supported.")


# def call_llm(prompt: str) -> list:
#     """Send the prompt to Azure OpenAI and parse the response as a list of violations."""
#     client = azure_llm_client()

#     response = client.chat.completions.create(
#         model=os.environ["AZURE_OPENAI_DEPLOYMENT"],
#         messages=[{"role": "user", "content": prompt}],
#         max_tokens=8000
#     )

#     raw = response.choices[0].message.content.strip()

#     # Strip markdown code fences if present
#     if raw.startswith("```"):
#         raw = raw.split("```")[1]
#         if raw.startswith("json"):
#             raw = raw[4:]
#     raw = raw.strip()

#     return json.loads(raw)



def call_llm(prompt: str) -> list:

    client = azure_llm_client()
    print(f"Inside LLM CALL FUNCTION *******************************")
    response = client.chat.completions.create(
        model=AZURE_OPENAI_DEPLOYMENT,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=8000
    )

    raw = response.choices[0].message.content.strip()

    # Remove markdown
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    raw = raw.strip()

    try:
        return json.loads(raw)
    except Exception:
        logger.error("Invalid JSON from LLM:")
        logger.error(raw)
        return []




def review_file(file_path: str, rules: dict, api_key: str, prompt_template: str = None) -> list:
    """
    Review a single file and return a list of violation records.
    Each record includes metadata fields for the final report.
    """
    logger.info(f"Reviewing: {file_path}")

    try:
        code = extract_code_from_file(file_path)
    except Exception as e:
        logger.error(f"Failed to read {file_path}: {e}")
        return []

    prompt = build_prompt(code, rules, prompt_template)

    try:
        print(f"**************************** LLM CALL *****************************")
        print(prompt)
        violations = call_llm(prompt)
    except Exception as e:
        logger.error(f"LLM call failed for {file_path}: {e}")
        return []

    file_name = Path(file_path).name
    
    records = []

    for v in violations:
        records.append({
            "s_no": None,           # Will be assigned globally after all files are reviewed
            "file_name": file_name,
            "rule_id": v.get("rule_id", ""),
            "rule_name": v.get("rule_name", ""),
            "code_snippet": v.get("code_snippet", ""),
            "violation_reason": v.get("violation_reason", ""),
            "severity_level": v.get("severity_level", ""),
            "reviewer_comment": v.get("reviewer_comment", ""),
            "timestamp": timestamp
        })

    logger.info(f"  -> {len(records)} violation(s) found in {file_name}")
    return records


def review_files(file_paths: list, rules_path: str = "rules.json", api_key: str = None,
                 output_path: str = None, prompt_template: str = None) -> str:
    """
    Main entry point. Reviews one or more files and writes the final JSON report.

    Args:
        file_paths: List of .py or .ipynb file paths to review
        rules_path: Path to rules.json
        api_key: Anthropic API key (falls back to ANTHROPIC_API_KEY env var)
        output_path: Where to write the output JSON report
        prompt_template: The prompt template to use for LLM review


    Returns:
        Path to the output report file
    """
    if prompt_template is None:
        raise ValueError("prompt_template cannot be None")

    rules = load_rules(rules_path)
    print(f"Rules -----------------------{rules}")
    all_records = []

    for file_path in file_paths:
        records = review_file(file_path, rules, api_key, prompt_template)
        all_records.extend(records)

    # Assign global serial numbers
    for i, record in enumerate(all_records, start=1):
        record["s_no"] = i

    #output_path = f"output/{timestamp}/review_report.json"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_records, f, indent=2)

    logger.info(f"\nReview complete. {len(all_records)} total violation(s) found.")
    logger.info(f"Report saved to: {output_path}")
    return output_path

#from prompts.prompts import prompt


def main():

    prompt = """

You are an expert ETL code reviewer specializing in PySpark and Python best practices on Databricks.

Review the following code against the rules provided below. For EVERY violation you find, return a JSON array of violation objects.

RULES:
{rules}

CODE TO REVIEW:
```
{code}
```

INSTRUCTIONS:
- Carefully check each rule against the code.
- For each violation found, extract the EXACT line(s) of code (maximum 2 lines) that cause the violation.
- Return ONLY a valid JSON array. No explanation, no markdown, no preamble.
- If no violations found, return an empty array: []
- Please do not fill the reviewer comment, that is a action for actual reviewer.
Each object in the array must have exactly these fields:
{
  "rule_id": "<rule id e.g. PS001>",
  "rule_name": "<rule name>",
  "code_snippet": "<exact offending line(s) of code, max 2 lines>",
  "violation_reason": "<concise explanation of why this is a violation>",
  "severity_level": "<Critical|High|Medium|Low>",
  "reviewer_comment": ""
}

Return ONLY the JSON array.

"""

    parser = argparse.ArgumentParser(description="ETL Code Reviewer for Databricks PySpark/Python files")
    parser.add_argument("files", nargs="+", help="Path(s) to .py or .ipynb file(s) to review")
    parser.add_argument("--rules", default="C:\\Learning\\GEN_AI_LEARNING\\MY_AI_EAGLE\\Eagle_Workspace\\Python_Core\\Yuvas_Code_Reviewer\\rules\\pyspark_rules.json", help="Path to rules.json (default: rules.json)")
    parser.add_argument("--output", default=f"C:\\Learning\\GEN_AI_LEARNING\\MY_AI_EAGLE\\Eagle_Workspace\\Python_Core\\Yuvas_Code_Reviewer\\output\\{timestamp_1}_review_report.json", help="Output report file path (default: review_report.json)")
    #parser.add_argument("--prompt", default="C:\\Learning\\GEN_AI_LEARNING\\MY_AI_EAGLE\\Eagle_Workspace\\Python_Core\\Yuvas_Code_Reviewer\\prompts\\prompt.txt", help="Path to prompt.txt (default: prompt.txt)")
    args = parser.parse_args()
    review_files(
        file_paths=args.files,
        rules_path=args.rules,
        output_path=args.output,
        prompt_template=prompt
    )


if __name__ == "__main__":
    main()
