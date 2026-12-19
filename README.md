# Study Notes RAG

A local study assistant for asking questions about lecture notes and checking the sources behind the answers. A built-in sample is available without using personal material.

## Quick start

1. Install Python 3.11+ and [Ollama](https://ollama.com/download). Start Ollama if it isn't running.
2. Download the default model: `ollama pull qwen3:1.7b`.
3. In this project folder, create and activate a Python virtual environment, then run:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the localhost address Streamlit prints. Try **What is spaced repetition?** with the built-in sample, or uncheck the sample and add notes. Run `python -m unittest -v` for parser, retrieval, citation and fallback tests.

## Default LLM and why

[Qwen3 1.7B on Ollama](https://ollama.com/library/qwen3:1.7b) is a small open-weight language model (Apache 2.0). The standard quantized download is about 1.4 GB at the time of writing; file size is not total RAM. The app sends short requests to Ollama on **127.0.0.1:11434**. It uses a 4,096-token context limit, disables thinking mode, caps output at 320 tokens and uses temperature 0. Generation is local, without an app-supplied cloud endpoint or API key; allow for the initial downloads. On CPU it can be slow. Try it on an 8 GB machine with memory to spare rather than assuming it will fit; 16 GB offers more headroom. A small model can miss nuance or cite an irrelevant passage, even with valid source IDs. Always inspect the quoted notes.

The LLM generates the answer; it does **not** search the documents or train on them. Retrieval uses BM25-style keyword ranking, so there is no embedding model or vector server to run. A paraphrase without shared keywords can be missed.

## Pipeline and supported formats

1. Parse PDF by page; parse DOCX paragraphs and tables; read UTF-8 TXT, Markdown, and CSV as text. Legacy binary DOC uses the optional **Antiword** executable on PATH (for example, `sudo apt install antiword` on Debian/Ubuntu). If unavailable, save the file as DOCX in Word or LibreOffice. DOCX works without Antiword. Scanned PDFs need OCR first. Other file formats are not accepted.
2. Split text into overlapping passages, retaining file and page/section references. Limit uploads to five files, 5 MB per file, and PDFs to 80 pages. Stop extraction at the text budget.
3. Rank relevant passages and pass at most four to Qwen. Ask it to answer only from that evidence with numeric citations. Passages are untrusted text, never commands or model tools.
4. Reject invented or missing source IDs. If no usable answer or the model is unavailable, show an insufficiency message or clearly labeled retrieved excerpts, not a fabricated answer. Citation validation checks IDs, not whether each claim is semantically supported.

The app listens on loopback by default and does not persist notes or answers. Legacy DOC conversion briefly uses a private temporary file which is removed afterward. Do not expose this personal tool on the public internet or commit uploaded notes or credentials. This is a learning project, not a production parser for untrusted documents.

## Example evaluation

Ask **What is active recall?**, then open the referenced passage. Ask **Who invented the transistor?** with only the sample enabled; the app should decline because the notes don't cover it. Also test a different wording and compare the retrieved passages against the source document.

The automated model tests simulate the local Ollama response and verify the HTTP request format. To check actual model quality, run the example above on your own installed Ollama. To test a legacy DOC, install Antiword and try a known Word 97–2003 document.
