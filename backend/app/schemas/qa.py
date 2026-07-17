from typing import List
from pydantic import BaseModel, Field

class QACase(BaseModel):
    Title: str = Field(description="A short, descriptive title of the test case.")
    Purpose: str = Field(description="The objective or purpose of testing this requirement.")
    Steps: List[str] = Field(description="Sequential, numbered steps to execute the test case.")
    ExpectedResult: str = Field(description="The expected system behavior or result upon execution.")
    Priority: str = Field(description="The importance of the test case. Must be one of: High, Medium, Low.")
    RequirementTraceability: str = Field(description="The document heading or section path that this test case traces back to.")

class QAList(BaseModel):
    test_cases: List[QACase] = Field(description="A list of 3 to 5 generated QA test cases.")
