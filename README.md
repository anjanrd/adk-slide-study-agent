# ADK Slide Study Agent

A Google ADK agent that helps study lecture slide PDFs. It uses:

- Google ADK for agent orchestration
- Gemini API for reasoning
- MCP filesystem server for controlled local file access
- `pypdf` for PDF text extraction

## Features

- List available PDF slide decks
- Extract readable text from PDFs
- Search across PDFs for concepts or formulas
- Generate topic maps
- Create study roadmaps
- Pull formulas with source file/page references when available

## Project structure

```text
multi_tool_agent/
  agent.py
  __init__.py
slide_pdfs/
  your local PDFs here