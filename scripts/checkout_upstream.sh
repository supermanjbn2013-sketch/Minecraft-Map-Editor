#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$ROOT/upstream/BedrockMap"

# BedrockMap's recorded bedrock-level gitlink points to a commit that is no
# longer fetchable from the backend repository. Pin a reachable revision
# explicitly so local and CI source checkouts are reproducible.
rm -rf "$UPSTREAM"
mkdir -p "$(dirname "$UPSTREAM")"

git clone --no-checkout https://github.com/bedrock-dev/BedrockMap.git "$UPSTREAM"
git -C "$UPSTREAM" checkout --detach bdd451016ffd68f31a4d7cf304b5ee53ff6ebb39

rm -rf "$UPSTREAM/bedrock-level"
git clone --no-checkout https://github.com/bedrock-dev/bedrock-level.git "$UPSTREAM/bedrock-level"
git -C "$UPSTREAM/bedrock-level" checkout --detach dc219869e3b515689c95c3174e675982f37e80c9

echo "BedrockMap: $(git -C "$UPSTREAM" rev-parse HEAD)"
echo "bedrock-level: $(git -C "$UPSTREAM/bedrock-level" rev-parse HEAD)"
