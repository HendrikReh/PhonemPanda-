# PhonemPanda

A web-based German pronunciation trainer designed for Chinese-L1 learners. Record yourself saying a German word, and get instant phoneme-level feedback powered by Azure Speech Services.

Words are grouped by phonetic challenge areas that are typically difficult for Chinese speakers: umlauts, the uvular R, CH sounds, consonant clusters, vowel length contrasts, diphthongs, and W/V distinctions.

## System Requirements

- Python 3.12+
- [ffmpeg](https://ffmpeg.org/) (converts browser WebM/Opus audio to PCM WAV)
- An [Azure Speech Services](https://azure.microsoft.com/en-us/products/ai-services/speech-services) key
- A modern browser with microphone access

## Installation

```bash
# Install ffmpeg (macOS)
brew install ffmpeg

# Create a virtual environment and install dependencies
uv venv
uv pip install -e .
```

## Configuration

Set the following environment variables before starting the server:

| Variable             | Description                          | Default      |
|----------------------|--------------------------------------|--------------|
| `AZURE_SPEECH_KEY`   | Your Azure Speech Services API key   | *(required)* |
| `AZURE_SPEECH_REGION`| Azure region for the Speech resource | `westeurope` |

Example:

```bash
export AZURE_SPEECH_KEY="your-key-here"
export AZURE_SPEECH_REGION="westeurope"
```

## Running

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Then open http://127.0.0.1:8000 in your browser.

### Docker

```bash
docker build -t phonem-panda .
docker run -p 8000:8000 \
  -e AZURE_SPEECH_KEY="your-key-here" \
  -e AZURE_SPEECH_REGION="westeurope" \
  phonem-panda
```

## Updating the Word List

Words live in `app/words.py` in the `WORD_LIST` list. Each entry is a dictionary with three fields:

```python
{"word": "Müde", "hint": "Lippen runden wie bei 'u', aber 'i' sagen", "category": "Umlaute"}
```

| Field      | Description                                                    |
|------------|----------------------------------------------------------------|
| `word`     | The German word to practise                                    |
| `hint`     | A short pronunciation tip shown to the learner (in German)     |
| `category` | Groups the word in the UI; pick an existing category or add a new one |

To add words, append entries to `WORD_LIST`. New categories appear in the UI automatically. Restart the server after editing.

## Project Structure

```
app/
  main.py          FastAPI application and API routes
  assessment.py    Audio conversion (ffmpeg) + Azure pronunciation assessment
  words.py         Word list and category helpers
  config.py        Settings from environment variables
static/
  index.html       Single-page frontend
Dockerfile         Container build
pyproject.toml     Python dependencies
```
