#!/usr/bin/env bash
# Rebuild and re-sign the ZTUN server list.
#   usage: ./refresh.sh [links-file] [list-version]
# Env: ZTUN_KEY (private key path, default ./keys/private.key)
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LINKS="${1:-$DIR/links/verified-links.txt}"
VERSION="${2:-$(date +%Y%m%d%H)}"
KEY="${ZTUN_KEY:-$DIR/keys/private.key}"

JAR="$DIR/ztun-parse.jar"
[ -f "$JAR" ] || { echo "ztun-parse.jar missing next to this script (it is 142 KB; it ships in the ztun-servers delivery zip)." >&2; exit 1; }
[ -f "$KEY" ] || { echo "private key not found: $KEY" >&2; exit 1; }

LIB="$DIR/lib"
mkdir -p "$LIB"
fetch() { # url file
  [ -f "$LIB/$2" ] || curl -fsSL -o "$LIB/$2" "$1"
}
M=https://repo1.maven.org/maven2
fetch "$M/org/jetbrains/kotlin/kotlin-stdlib/2.1.20/kotlin-stdlib-2.1.20.jar" kotlin-stdlib.jar
fetch "$M/org/jetbrains/kotlinx/kotlinx-serialization-core-jvm/1.7.3/kotlinx-serialization-core-jvm-1.7.3.jar" kotlinx-serialization-core.jar
fetch "$M/org/jetbrains/kotlinx/kotlinx-serialization-json-jvm/1.7.3/kotlinx-serialization-json-jvm-1.7.3.jar" kotlinx-serialization-json.jar

java -cp "$JAR:$LIB/kotlin-stdlib.jar:$LIB/kotlinx-serialization-core.jar:$LIB/kotlinx-serialization-json.jar" \
  ParseAllKt "$LINKS" "$DIR/build/profiles.json"

python3 "$DIR/sign_servers.py" sign --key "$KEY" \
  --profiles "$DIR/build/profiles.json" --version "$VERSION" --ttl-hours 720 \
  --out "$DIR/servers.json"

echo "published: $DIR/servers.json (list_version $VERSION) - commit it, the app fetches it from the repo root"
