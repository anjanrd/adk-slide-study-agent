# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
from typing import Optional

from google.adk.agents import Agent
from google.adk.tools.mcp_tool.mcp_toolset import (
    MCPToolset,
    StdioConnectionParams,
    StdioServerParameters,
)
from pypdf import PdfReader


SLIDE_FOLDER = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "slide_pdfs")
)


def _safe_path(filename: str) -> str:
    """Return a safe absolute path inside SLIDE_FOLDER."""
    candidate = os.path.abspath(os.path.join(SLIDE_FOLDER, filename))

    if not candidate.startswith(SLIDE_FOLDER):
        raise ValueError("Access outside slide_pdfs is not allowed.")

    if not os.path.exists(candidate):
        raise FileNotFoundError(f"File not found: {filename}")

    return candidate


def _safe_pdf_path(filename: str) -> str:
    """Return a safe absolute path inside SLIDE_FOLDER for a PDF filename."""
    candidate = _safe_path(filename)

    if not candidate.lower().endswith(".pdf"):
        raise ValueError("Only PDF files are supported.")

    return candidate


def list_pdf_files() -> dict:
    """
    List all PDF files available in the slide_pdfs folder.

    Returns:
        A dictionary containing the available PDF filenames.
    """
    try:
        files = sorted(
            file
            for file in os.listdir(SLIDE_FOLDER)
            if file.lower().endswith(".pdf")
        )

        return {
            "status": "success",
            "folder": SLIDE_FOLDER,
            "count": len(files),
            "pdf_files": files,
        }

    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
        }


def extract_pdf_text(filename: str, max_pages: Optional[int] = 5) -> dict:
    """
    Extract readable text from a PDF file inside slide_pdfs.

    Args:
        filename: Name of the PDF file, for example 'constrained_dynamics.pdf'.
        max_pages: Maximum number of pages to read from the start of the PDF.

    Returns:
        A dictionary containing extraction status, source filename, number of
        pages read, and extracted text.
    """
    try:
        pdf_path = _safe_pdf_path(filename)
        reader = PdfReader(pdf_path)

        total_pages = len(reader.pages)
        pages_to_read = total_pages if max_pages is None else min(max_pages, total_pages)

        chunks = []
        for page_index in range(pages_to_read):
            page = reader.pages[page_index]
            text = page.extract_text() or ""
            chunks.append(f"\n--- Page {page_index + 1} ---\n{text}")

        extracted_text = "\n".join(chunks).strip()

        if not extracted_text:
            return {
                "status": "no_text_found",
                "source_file": filename,
                "total_pages": total_pages,
                "pages_read": pages_to_read,
                "text": "",
                "message": (
                    "No selectable text was extracted. The PDF may contain "
                    "scanned images or equations stored as images."
                ),
            }

        return {
            "status": "success",
            "source_file": filename,
            "total_pages": total_pages,
            "pages_read": pages_to_read,
            "text": extracted_text,
        }

    except Exception as e:
        return {
            "status": "error",
            "source_file": filename,
            "error": str(e),
        }

def extract_all_pdf_text(max_pages_per_pdf: int = 8) -> dict:
    """
    Extract readable text from all PDF files in slide_pdfs.

    Args:
        max_pages_per_pdf: Maximum number of pages to read from each PDF.

    Returns:
        A dictionary containing extracted text grouped by source PDF.
    """
    try:
        pdf_files = sorted(
            file
            for file in os.listdir(SLIDE_FOLDER)
            if file.lower().endswith(".pdf")
        )

        documents = []

        for filename in pdf_files:
            result = extract_pdf_text(filename, max_pages=max_pages_per_pdf)

            if result.get("status") == "success":
                documents.append(
                    {
                        "source_file": filename,
                        "total_pages": result.get("total_pages"),
                        "pages_read": result.get("pages_read"),
                        "text": result.get("text", ""),
                    }
                )
            else:
                documents.append(
                    {
                        "source_file": filename,
                        "status": result.get("status"),
                        "message": result.get("message") or result.get("error"),
                    }
                )

        return {
            "status": "success",
            "pdf_count": len(pdf_files),
            "max_pages_per_pdf": max_pages_per_pdf,
            "documents": documents,
        }

    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
        }

def search_pdf_text(query: str, max_matches_per_file: int = 5) -> dict:
    """
    Search all PDF files in slide_pdfs for a query string.

    Args:
        query: Search term, for example 'entropy' or 'Lagrange'.
        max_matches_per_file: Maximum page matches to return per PDF.

    Returns:
        A dictionary containing matching PDF files, page numbers, and snippets.
    """
    try:
        query_lower = query.lower()
        results = []

        pdf_files = [
            file
            for file in os.listdir(SLIDE_FOLDER)
            if file.lower().endswith(".pdf")
        ]

        for filename in sorted(pdf_files):
            pdf_path = _safe_pdf_path(filename)
            reader = PdfReader(pdf_path)
            file_matches = []

            for page_index, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                text_lower = text.lower()

                if query_lower in text_lower:
                    position = text_lower.find(query_lower)
                    start = max(0, position - 250)
                    end = min(len(text), position + 250)
                    snippet = text[start:end].replace("\n", " ").strip()

                    file_matches.append(
                        {
                            "page": page_index + 1,
                            "snippet": snippet,
                        }
                    )

                if len(file_matches) >= max_matches_per_file:
                    break

            if file_matches:
                results.append(
                    {
                        "source_file": filename,
                        "matches": file_matches,
                    }
                )

        return {
            "status": "success",
            "query": query,
            "match_count": sum(len(item["matches"]) for item in results),
            "results": results,
        }

    except Exception as e:
        return {
            "status": "error",
            "query": query,
            "error": str(e),
        }


root_agent = Agent(
    name="slide_study_agent",
    model="gemini-2.5-flash",
    description=(
        "A study assistant that uses local PDF extraction tools and a filesystem "
        "MCP server to inspect lecture slides."
    ),
    instruction="""
You are a study assistant for lecture slides stored in a local folder.

You have these tools:
1. list_pdf_files: list available PDF slide decks.
2. extract_pdf_text: extract readable text from a chosen PDF.
3. extract_all_pdf_text: extract readable text from all PDF slide decks.
4. search_pdf_text: search all PDFs for a specific term.
5. Filesystem MCP tools: list files and read text files.

Rules:
1. Always use tools before answering questions about slide content.
2. Do not invent slide content.
3. Mention source file names and page numbers whenever available.
4. For formula requests, use search_pdf_text with likely formula keywords and symbols.
5. If search does not find content, say it was not found in available PDFs.
6. Do not create, edit, delete, or move files.
7. If PDF extraction returns no_text_found, explain that the PDF may be image-based.

For "list topics":
- Use list_pdf_files first.
- Use extract_all_pdf_text with max_pages_per_pdf=8.
- Identify topics from the extracted text.
- Group topics by source file.
- Separate major topics, subtopics, and formulas/keywords if visible.

For "create study plan":
- Use list_pdf_files first.
- Use extract_all_pdf_text with max_pages_per_pdf=8.
- Infer prerequisite order from the slide topics.
- Create a day-wise roadmap.
- Include concept learning, derivations, formula revision, and practice problems.
- Mention which slide files each day uses.

For "pull formulas":
- Use search_pdf_text with the user's requested topic.
- Also search likely related keywords.
- Extract surrounding context.
- Return formula, meaning of symbols, and source file/page when available.
""",
    tools=[
        list_pdf_files,
        extract_pdf_text,
        search_pdf_text,
        extract_all_pdf_text,
        MCPToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command="npx",
                    args=[
                        "-y",
                        "@modelcontextprotocol/server-filesystem",
                        SLIDE_FOLDER,
                    ],
                ),
            ),
        ),
    ],
)