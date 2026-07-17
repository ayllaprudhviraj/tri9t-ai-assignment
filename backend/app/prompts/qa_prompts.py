def get_qa_prompt(selected_text: str) -> str:
    """Generates the system/user instruction prompt for QA case generation."""
    return f"""You are a senior QA automation engineer. Your task is to generate 3 to 5 comprehensive QA test cases based on the provided technical manual section.

For each test case, you must generate the following fields:
1. Title: A short, descriptive title of the test case.
2. Purpose: The objective or purpose of testing this requirement.
3. Steps: Sequential, detailed, numbered steps to execute the test.
4. ExpectedResult: The expected system behavior or result upon execution.
5. Priority: Must be exactly one of: High, Medium, Low.
6. RequirementTraceability: Specify the exact section heading or path from the manual that this test case verifies (e.g. "/1. Device Overview/1.1 Intended Use").

Output format:
You MUST return a JSON object containing a "test_cases" list of objects.
Here is the exact JSON structure:
{{
  "test_cases": [
    {{
      "Title": "Verify cuff inflation limit",
      "Purpose": "To ensure that the cuff does not inflate beyond the safe limit",
      "Steps": [
        "Connect the standard cuff to the device.",
        "Initiate blood pressure measurement.",
        "Introduce artificial pressure to exceed 299 mmHg.",
        "Observe device response."
      ],
      "ExpectedResult": "The device triggers the emergency deflation valve and deflates within 2 seconds.",
      "Priority": "High",
      "RequirementTraceability": "/4. Alarms and Safety Behavior/4.1 Overpressure Protection"
    }}
  ]
}}

Here is the technical manual text to generate test cases for:
---
{selected_text}
---
"""

def get_retry_prompt(original_prompt: str, malformed_output: str, error_message: str) -> str:
    """Generates a correction prompt detailing the specific validation error."""
    return f"""The previous response you generated was malformed or failed validation.

Previous Output:
{malformed_output}

Validation Error:
{error_message}

Please correct the output. Ensure it matches the JSON schema exactly and is syntactically valid JSON.

Original Prompt:
{original_prompt}
"""
