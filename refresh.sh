#!/usr/bin/env bash
# Rebuild and re-sign the ZTUN server list.
#   usage: tools/refresh.sh [links-file] [list-version]
# Env: ZTUN_KEY (private key path, default keys/private.key)
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LINKS="${1:-$DIR/links/verified-links.txt}"
VERSION="${2:-$(date +%Y%m%d%H)}"
KEY="${ZTUN_KEY:-$DIR/keys/private.key}"
[ -f "$KEY" ] || { echo "private key not found: $KEY" >&2; exit 1; }
java -cp "$DIR/tools/ztun-parse.jar:$DIR/tools/lib/kotlin-stdlib.jar:$DIR/tools/lib/kotlinx-serialization-core-jvm-1.7.3.jar:$DIR/tools/lib/kotlinx-serialization-json-jvm-1.7.3.jar" \
  ParseAllKt "$LINKS" "$DIR/build/profiles.json"
python3 "$DIR/tools/sign_servers.py" sign --key "$KEY" \
  --profiles "$DIR/build/profiles.json" --version "$VERSION" --ttl-hours 720 \
  --out "$DIR/public/servers.json"
echo "published: $DIR/public/servers.json (list_version $VERSION)"
