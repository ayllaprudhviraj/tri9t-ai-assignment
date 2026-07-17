import os
import json
import logging
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database.init_db import init_db

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

client = TestClient(app)

def run_integration_test():
    logger.info("=== STEP 1: Initializing Database ===")
    init_db()

    # Define manual PDF paths (copied in workspace)
    pdf_v1_path = "../pdf_data/ct200_manual.pdf"
    pdf_v2_path = "../pdf_data/ct200_manual_v2.pdf"

    if not os.path.exists(pdf_v1_path) or not os.path.exists(pdf_v2_path):
        logger.error(f"Missing manual PDFs in pdf_data directory. V1 exists: {os.path.exists(pdf_v1_path)}, V2 exists: {os.path.exists(pdf_v2_path)}")
        return

    logger.info("=== STEP 2: Ingesting Document Version 1 ===")
    with open(pdf_v1_path, "rb") as f:
        response = client.post(
            "/documents/upload",
            data={"document_name": "CardioTrack CT-200", "version": "1.0"},
            files={"file": (os.path.basename(pdf_v1_path), f, "application/pdf")}
        )
    
    if response.status_code != 201:
        logger.error(f"Upload V1 failed: {response.text}")
        return
        
    v1_result = response.json()
    doc_id = v1_result["document_id"]
    v1_version_id = v1_result["version_id"]
    logger.info(f"Ingested V1 successfully! Document ID: {doc_id}, Version ID: {v1_version_id}")
    logger.info(f"V1 Nodes breakdown: {v1_result['status_breakdown']}")

    logger.info("=== STEP 3: Searching Nodes inside Version 1 ===")
    # Search for specifications node and battery life node
    search_resp = client.get("/nodes", params={"version": "1.0", "heading": "Battery"})
    if search_resp.status_code != 200 or not search_resp.json():
        logger.error("Failed to find Battery Life node.")
        return
    
    battery_node = search_resp.json()[0]
    logger.info(f"Found node: {battery_node['heading']} (ID: {battery_node['id']})")
    
    # Let's search for "Cuff Inflation Sequence"
    search_resp = client.get("/nodes", params={"version": "1.0", "heading": "Cuff Inflation"})
    cuff_node = search_resp.json()[0]
    logger.info(f"Found node: {cuff_node['heading']} (ID: {cuff_node['id']})")
    
    # Let's search for "Intended Use" (which we expect to remain unchanged in V2)
    search_resp = client.get("/nodes", params={"version": "1.0", "heading": "Intended Use"})
    intended_use_node = search_resp.json()[0]
    logger.info(f"Found node: {intended_use_node['heading']} (ID: {intended_use_node['id']})")

    logger.info("=== STEP 4: Creating a Node Selection ===")
    # Select: Battery Life, Cuff Inflation, and Intended Use
    selection_ids = [battery_node["id"], cuff_node["id"], intended_use_node["id"]]
    sel_payload = {
        "name": "Battery & Operation Selection",
        "document_id": doc_id,
        "version_str": "1.0",
        "node_ids": selection_ids
    }
    sel_resp = client.post("/selection", json=sel_payload)
    if sel_resp.status_code != 201:
        logger.error(f"Failed to create selection: {sel_resp.text}")
        return
        
    selection_data = sel_resp.json()
    selection_id = selection_data["id"]
    logger.info(f"Created selection successfully! Selection ID: {selection_id}")

    logger.info("=== STEP 5: Generating QA Test Cases ===")
    # Check if Gemini key is available. If not, mock the generation.
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    
    if gemini_key:
        logger.info("GEMINI_API_KEY detected. Invoking actual Gemini API...")
        qa_resp = client.post("/generate-testcases", json={"selection_id": selection_id})
    else:
        logger.info("No GEMINI_API_KEY detected. Running with mocked Gemini call...")
        mock_qa_output = {
            "test_cases": [
                {
                    "Title": "Verify battery life cycles",
                    "Purpose": "To check battery cycle estimations under typical use",
                    "Steps": ["Configure device with new AA batteries.", "Run 300 cycles.", "Observe battery status indicator."],
                    "ExpectedResult": "The battery remains above low-battery warning limit (15%) until near 300 cycles.",
                    "Priority": "Medium",
                    "RequirementTraceability": "/2. Physical and Electrical Specifications/2.1 General Specifications/2.1.1.1 Battery Life Under Typical Use"
                },
                {
                    "Title": "Verify cuff inflation increments",
                    "Purpose": "Verify inflation increments when pulse is not detected",
                    "Steps": ["Initiate measurement.", "Prevent pulse detection.", "Monitor inflation pressure increments."],
                    "ExpectedResult": "The device inflates in 40 mmHg increments up to 299 mmHg limit.",
                    "Priority": "High",
                    "RequirementTraceability": "/3. Device Operation/3.2 Cuff Inflation Sequence"
                }
            ]
        }
        
        # Patch the _call_gemini method in LLMService
        with patch("backend.app.services.llm_service.LLMService._call_gemini", return_value=json.dumps(mock_qa_output)):
            qa_resp = client.post("/generate-testcases", json={"selection_id": selection_id})

    if qa_resp.status_code != 200:
        logger.error(f"QA test case generation failed: {qa_resp.text}")
        return
        
    qa_cases = qa_resp.json()
    logger.info(f"Generated {len(qa_cases)} QA Test Cases!")
    for idx, case in enumerate(qa_cases):
        logger.info(f"  Test Case {idx+1}: {case['Title']} (Priority: {case['Priority']})")
        logger.info(f"    Traceability: {case['RequirementTraceability']}")
        logger.info(f"    Expected: {case['ExpectedResult']}")

    logger.info("=== STEP 6: Ingesting Document Version 2 ===")
    with open(pdf_v2_path, "rb") as f:
        response = client.post(
            "/documents/upload",
            data={"document_name": "CardioTrack CT-200", "version": "2.0"},
            files={"file": (os.path.basename(pdf_v2_path), f, "application/pdf")}
        )
        
    if response.status_code != 201:
        logger.error(f"Upload V2 failed: {response.text}")
        return
        
    v2_result = response.json()
    logger.info("Ingested V2 successfully!")
    logger.info(f"V2 Nodes breakdown: {v2_result['status_breakdown']}")

    logger.info("=== STEP 7: Running Staleness & Diff Detection ===")
    stale_resp = client.get(f"/staleness/{selection_id}")
    if stale_resp.status_code != 200:
        logger.error(f"Staleness check failed: {stale_resp.text}")
        return
        
    staleness_result = stale_resp.json()
    logger.info(f"Selection Staleness Status: {staleness_result['is_stale']}")
    
    stale_nodes = staleness_result.get("stale_nodes", [])
    logger.info(f"Found {len(stale_nodes)} stale nodes in this selection:")
    
    for s_node in stale_nodes:
        logger.info(f"\n--- Stale Node: {s_node['heading']} ---")
        logger.info(f"Reason: {s_node['reason']}")
        logger.info(f"Old Content Hash: {s_node['old_hash']}")
        logger.info(f"New Content Hash: {s_node['new_hash']}")
        logger.info("Lightweightunified diff:")
        logger.info(s_node["diff_summary"])

    logger.info("\n=== INTEGRATION TEST COMPLETE ===")

if __name__ == "__main__":
    run_integration_test()
