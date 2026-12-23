#!/usr/bin/env bash
# Build download/grandma-translator.zip for the Claude app upload.
# The folder inside must be named exactly "grandma-translator" (= the skill name).
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist download/grandma-translator.zip && mkdir -p dist/stage/grandma-translator download
cp -r SKILL.md LICENSE README.md references scripts samples dist/stage/grandma-translator/
find dist/stage -name '__pycache__' -prune -exec rm -rf {} +
(cd dist/stage && zip -qr ../../download/grandma-translator.zip grandma-translator)
rm -rf dist
echo "built download/grandma-translator.zip"
