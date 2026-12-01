#!/usr/bin/env bash
# Local reproduction of the Netlify build command (owner: deploy-engineer / Remy).
# Usage: bash scripts/build_local.sh
# Uses the sandbox proxy CA bundle only if it exists (local runs); never used on Netlify.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
if [ -f /root/.ccr/ca-bundle.crt ]; then export SSL_CERT_FILE=/root/.ccr/ca-bundle.crt; fi
export NLTK_DATA="$PWD/site/nltk_data"
"$PY" -m nltk.downloader -q -d site/nltk_data punkt_tab stopwords vader_lexicon
"$PY" scripts/prune_nltk_data.py site/nltk_data
"$PY" -c "import nltk; nltk.data.path.insert(0,'site/nltk_data'); [nltk.data.find(r) for r in ('tokenizers/punkt_tab','corpora/stopwords','sentiment/vader_lexicon.zip')]; print('NLTK data OK')"
(cd site && rm -f nltk_data.zip && "$PY" -m zipfile -c nltk_data.zip nltk_data)
"$PY" pipeline/build_site_data.py
echo "Build complete. Serve with: (cd site && $PY -m http.server 8000)"
