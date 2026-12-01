#!/usr/bin/env bash
# Local reproduction of the Netlify build command (owner: deploy-engineer / Remy).
# Usage: bash scripts/build_local.sh
# Machine-specific CA bundles are set by the caller (e.g. SSL_CERT_FILE=... bash scripts/build_local.sh);
# no local paths are committed here. Never used on Netlify.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
export NLTK_DATA="$PWD/site/nltk_data"
"$PY" -m nltk.downloader -q -d site/nltk_data punkt_tab stopwords vader_lexicon
"$PY" scripts/prune_nltk_data.py site/nltk_data
"$PY" -c "import nltk; nltk.data.path.insert(0,'site/nltk_data'); [nltk.data.find(r) for r in ('tokenizers/punkt_tab','corpora/stopwords','sentiment/vader_lexicon.zip')]; print('NLTK data OK')"
(cd site && rm -f nltk_data.zip && "$PY" -m zipfile -c nltk_data.zip nltk_data)
"$PY" pipeline/build_site_data.py
echo "Build complete. Serve with: (cd site && $PY -m http.server 8000)"
