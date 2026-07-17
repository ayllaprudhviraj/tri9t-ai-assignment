import os
import re
import uuid
import hashlib
import pdfplumber
from typing import List, Dict, Any

class PDFParser:
    def __init__(self):
        # Matches headings like "1. Device Overview", "1.1 Intended Use", "2.1.1.1 Battery Life"
        self.heading_pattern = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s+(.+)$")

    def clean_text_line(self, line: str) -> str:
        """Clean up unwanted characters or control characters from a line."""
        # Replace replacement characters or weird hyphens if any
        line = line.replace("\ufffd", "-")
        line = line.replace("—", "—")  # ensure standard em-dash
        line = line.replace("–", "–")  # ensure standard en-dash
        return line.strip()

    def replace_tables_in_text(self, page_text: str, tables: List[List[List[str]]]) -> str:
        """Finds table content in raw page text and replaces it with structured Markdown tables."""
        if not tables:
            return page_text

        lines = page_text.split("\n")
        for table in tables:
            if not table or not table[0]:
                continue

            # Clean and format table rows
            cleaned_table = []
            for row in table:
                cleaned_row = []
                for cell in row:
                    if cell is None:
                        cleaned_row.append("")
                    else:
                        # Replace newlines in cells to keep table single-lined per row
                        cleaned_row.append(str(cell).replace("\n", " ").strip())
                cleaned_table.append(cleaned_row)

            # Generate Markdown Table
            headers = cleaned_table[0]
            # If all header elements are empty, skip
            if not any(headers):
                continue
                
            markdown_rows = []
            markdown_rows.append("| " + " | ".join(headers) + " |")
            markdown_rows.append("| " + " | ".join(["---"] * len(headers)) + " |")
            for row in cleaned_table[1:]:
                markdown_rows.append("| " + " | ".join(row) + " |")
            markdown_table_str = "\n".join(markdown_rows)

            # Find matching lines in text to replace
            header_terms = [t for t in headers if t]
            if not header_terms:
                continue

            start_line_idx = -1
            end_line_idx = -1

            # Match first row (header) in raw lines
            for i, line in enumerate(lines):
                # Look for a line containing the first few header elements
                if len(header_terms) >= 2:
                    match_found = header_terms[0].lower() in line.lower() and header_terms[1].lower() in line.lower()
                else:
                    match_found = header_terms[0].lower() in line.lower()
                    
                if match_found:
                    start_line_idx = i
                    break

            if start_line_idx != -1:
                # Match last row in raw lines
                last_row = cleaned_table[-1]
                last_row_terms = [t for t in last_row if t]
                
                # Scan forward from start line to find the end of the table
                for j in range(start_line_idx, min(start_line_idx + len(cleaned_table) + 10, len(lines))):
                    if last_row_terms:
                        if len(last_row_terms) >= 2:
                            last_match = last_row_terms[0].lower() in lines[j].lower() and last_row_terms[1].lower() in lines[j].lower()
                        else:
                            last_match = last_row_terms[0].lower() in lines[j].lower()
                        
                        if last_match:
                            end_line_idx = j
                
                if end_line_idx == -1:
                    end_line_idx = min(start_line_idx + len(cleaned_table) - 1, len(lines) - 1)

                # Replace the raw text lines with our structured markdown table
                lines[start_line_idx:end_line_idx + 1] = [markdown_table_str]

        return "\n".join(lines)

    def parse(self, pdf_path: str, document_id: str, version_str: str, version_id: str) -> List[Dict[str, Any]]:
        """Parses a technical PDF and reconstructs its heading hierarchy and body text nodes."""
        combined_text_parts = []
        
        with pdfplumber.open(pdf_path) as pdf:
            for page_number, page in enumerate(pdf.pages):
                page_text = page.extract_text()
                if not page_text:
                    continue
                
                # Extract tables on this page
                tables = page.extract_tables()
                
                # Replace table text blocks with markdown tables
                page_text_with_tables = self.replace_tables_in_text(page_text, tables)
                
                combined_text_parts.append(f"\n# --- PAGE {page_number+1} ---\n")
                combined_text_parts.append(page_text_with_tables)

        combined_text = "\n".join(combined_text_parts)
        lines = combined_text.split("\n")
        
        nodes = []
        current_level_1 = 0
        active_nodes = {}  # heading_level -> node_dict
        
        # Create a default "root" or cover node in case there is intro text before first heading
        current_node = {
            "id": str(uuid.uuid4()),
            "document_id": document_id,
            "version_id": version_id,
            "version": version_str,
            "heading": "Document Cover & Introduction",
            "heading_level": 0,
            "parent_id": None,
            "body_lines": [],
            "path": "/Introduction",
            "heading_num": "0"
        }
        active_nodes[0] = current_node
        
        for line in lines:
            line_cleaned = self.clean_text_line(line)
            if not line_cleaned:
                continue
                
            # Skip page marker comments
            if line_cleaned.startswith("# --- PAGE"):
                continue
                
            match = self.heading_pattern.match(line_cleaned)
            is_heading = False
            
            if match:
                heading_num_str = match.group(1)
                heading_title = match.group(2).strip()
                
                # If it has a colon or seems like a list definition, it's not a section heading
                # E.g. "1. Normal: systolic..." or "4. Hypertension Stage 2: ..."
                if ":" not in heading_title and len(heading_title) < 100:
                    parts = heading_num_str.split(".")
                    level = len(parts)
                    
                    if level == 1:
                        # Sequential Level 1 heading validation
                        try:
                            num = int(parts[0])
                            if num == current_level_1 + 1:
                                is_heading = True
                                current_level_1 = num
                        except ValueError:
                            pass
                    else:
                        # Level > 1: Must match active parent heading prefix
                        parent_node = None
                        for l in range(level - 1, 0, -1):
                            if l in active_nodes:
                                parent_node = active_nodes[l]
                                break
                        
                        if parent_node and parent_node["heading_num"] != "0":
                            parent_num = parent_node["heading_num"]
                            if heading_num_str.startswith(parent_num + "."):
                                is_heading = True
            
            if is_heading:
                # Save previous node before starting a new one
                if current_node:
                    nodes.append(current_node)
                    
                heading_num_str = match.group(1)
                heading_title = match.group(2).strip()
                parts = heading_num_str.split(".")
                level = len(parts)
                
                # Find parent node based on current level hierarchy
                parent_id = None
                parent_path = ""
                parent_node = None
                for l in range(level - 1, -1, -1):
                    if l in active_nodes:
                        parent_node = active_nodes[l]
                        break
                
                if parent_node:
                    parent_id = parent_node["id"]
                    # Do not include root cover node in materialized paths
                    if parent_node["heading_level"] > 0:
                        parent_path = parent_node["path"]
                
                heading_full = line_cleaned
                path = f"{parent_path}/{heading_full}"
                
                node_id = str(uuid.uuid4())
                current_node = {
                    "id": node_id,
                    "document_id": document_id,
                    "version_id": version_id,
                    "version": version_str,
                    "heading": heading_full,
                    "heading_level": level,
                    "parent_id": parent_id,
                    "body_lines": [],
                    "path": path,
                    "heading_num": heading_num_str
                }
                
                active_nodes[level] = current_node
                # Clear deeper nested active levels
                for l in list(active_nodes.keys()):
                    if l > level:
                        del active_nodes[l]
            else:
                # Add body text line
                if current_node:
                    current_node["body_lines"].append(line)
                    
        if current_node:
            nodes.append(current_node)
            
        # Clean up cover node if it didn't gather any text
        if nodes and nodes[0]["heading_level"] == 0 and not nodes[0]["body_lines"]:
            nodes.pop(0)
            
        # Format bodies and content hashes
        final_nodes = []
        for n in nodes:
            body_text = "\n".join(n["body_lines"]).strip()
            # Clean up the body text en-dash/em-dash characters
            body_text = self.clean_text_line(body_text)
            
            node_dict = {
                "id": n["id"],
                "document_id": n["document_id"],
                "version_id": n["version_id"],
                "version": n["version"],
                "heading": n["heading"],
                "heading_level": n["heading_level"],
                "parent_id": n["parent_id"],
                "body": body_text,
                "content_hash": hashlib.sha256(body_text.encode("utf-8")).hexdigest(),
                "path": n["path"],
                "change_status": "new"  # Will be resolved during version comparison
            }
            final_nodes.append(node_dict)
            
        return final_nodes
