# AI Architecture Norm Assistant

Streamlit application for searching uploaded Kazakhstan architecture and construction standards in Kazakh and Russian.

## Features
- Modern responsive Streamlit interface
- Kazakh / Russian UI and response language
- Chat history stored locally in SQLite
- PDF upload and text extraction
- Source snippets with document name and PDF page number
- OpenAI embeddings + chat completion when an API key is configured
- Keyword-search fallback when no API key is configured
- Metadata catalogue of official document sources in `metadata/documents.json`

## Quick start (Windows / VS Code)
1. Extract the ZIP archive.
2. Open the extracted `AI_Architecture_Norm_Assistant` folder in VS Code.
3. Open Terminal and create a virtual environment:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
4. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
5. Copy `.env.example` to `.env` and add your own OpenAI API key. Keep `.env` private; never upload it or share it.
6. Start the app:
   ```powershell
   streamlit run app.py
   ```
7. Open **Құжаттар / Документы**, upload PDFs, and process them.

## Notes about the included PDF
`data/legacy_SNIP_RK_3.02-02-2009_public_buildings.pdf` is the public-buildings SNIP PDF supplied by the user. It is included for testing ingestion only. Its current validity/replacement status has not been verified. Do not treat it as a confirmed current standard.

The unrelated 1994 Cabinet resolution supplied in the conversation was intentionally excluded from the construction knowledge base.

## Official-source catalogue
See `metadata/documents.json` and `SOURCES.md`. The catalogue contains official source URLs discovered during preparation. The PDFs are not bundled where direct retrieval could not be verified. Download and upload the desired PDF files from the official fund through the app's Documents page.

## Important limitations
- This is a prototype, not a certified regulatory compliance system.
- It does not automatically verify whether a standard is currently in force.
- Search quality depends on the text extracted from uploaded PDFs. Scanned PDFs may need OCR before indexing.
- AI answers must be checked against the full official document, amendments, and applicable law before design or construction decisions.
