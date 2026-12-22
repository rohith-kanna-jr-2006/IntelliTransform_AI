# IntelliTransform AI

A local document-intelligence and decision-support prototype built with Streamlit, Ollama and ChromaDB.

## Quick start (Windows)
1. Extract this folder.
2. Install Python 3.11 and Ollama.
3. Open the Ollama desktop app. Confirm these models are available:
   - `llama3.2:1b`
   - `nomic-embed-text`
4. Double-click `Run_IntelliTransform.bat`, or run the commands below in PowerShell.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
ollama list
python -m streamlit run app.py
```

The app uses `llama3.2:1b` by default when it is installed. The model selector is in the sidebar.
No `.env` file is required for document Q&A, What-if analysis, Knowledge Gaps or Knowledge Map.
Image generation is optional and requires a valid `GEMINI_API_KEY` in `.env` (copy `.env.example` to `.env`).

## Main workflow
1. **Document Library** — upload PDF, TXT or Markdown files, or paste a note.
2. **Ask Intelligence** — ask questions and inspect retrieved evidence.
3. **What-if Simulator** — generate three domain-independent alternatives from the documents or a scenario entered by the user. Each alternative includes the change, benefits, risks, expected outcome, feasibility and confidence, followed by a comparative recommendation.
4. **Knowledge Gaps** — summarise a document, compare topics with a reference and inspect possible contradictions.
5. **Knowledge Map** — explore co-occurring concepts in the indexed text.
6. **Visual Studio** — optional Gemini-powered image generation.
7. **Activity** — review workspace actions.

## What-if analysis
The simulator is no longer restricted to price/discount calculations. It sends a bounded sample of document evidence plus the user's optional scenario and decision priority to the configured local LLM. It asks the model for three meaningfully different alternatives and a structured comparison. Outputs are qualitative decision support, not guaranteed predictions. Verify assumptions and evidence before acting.

## Performance and reliability notes
- Streamlit caches model discovery and the document list to reduce repeated loading.
- ChromaDB collection initialization is cached.
- Ollama requests have bounded connection/read timeouts and surface clearer errors.
- The dashboard presents product/workflow information rather than raw API keys or technical configuration.
- First model inference can take longer while Ollama loads the model into memory.
- Keep the Ollama desktop service running while using AI features.

## Known limitations
- Scanned/image-only PDFs need OCR; OCR is not included.
- Knowledge Map links terms that occur in the same text chunk; links are exploratory, not causal.
- Knowledge Gap coverage uses term matching and can miss synonyms.
- Scenario analysis depends on the local LLM and quality/coverage of source documents. It is not a guaranteed forecast.
