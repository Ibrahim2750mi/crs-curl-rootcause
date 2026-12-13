#!/bin/bash
# One-time setup: build curl's fuzzing dependencies (zlib, OpenSSL, nghttp2) once and save the
# result as a local image, so each patch check only recompiles curl.
#
# Why: a full `arvo compile` per check rebuilt OpenSSL every time and grew Docker Desktop's disk
# file to 53 GB (it never shrinks). Building deps once keeps each check fast (~2-3 min) and small.
#
# Usage: ./prebuild.sh        -> creates image arvo-402476456:prebuilt
set -euo pipefail
BASE="n132/arvo:402476456-vul"
OUT_IMAGE="arvo-402476456:prebuilt"
NAME="arvo-prebuild-$$"

docker run --name "$NAME" --cpuset-cpus 0-3 --entrypoint bash "$BASE" -c '
  set -e
  cd /src/curl_fuzzer
  arvo compile > /tmp/prebuild.log 2>&1 || { tail -30 /tmp/prebuild.log; exit 1; }
  # test servers for curl test suite (built once; make rebuilds them later only if needed)
  make -C /src/curl/tests/server -j2 > /tmp/prebuild_tests.log 2>&1
  # From now on, skip rebuilding the dependencies: handle_x.sh builds zlib/openssl/nghttp2
  touch /src/.deps_built
  sed -i "1a [ -f /src/.deps_built ] && exit 0  # deps prebuilt (prebuild.sh)" scripts/handle_x.sh
  echo "prebuild ok"
'
docker commit "$NAME" "$OUT_IMAGE" >/dev/null
docker rm "$NAME" >/dev/null
echo "saved $OUT_IMAGE"
docker images "$OUT_IMAGE" --format "{{.Repository}}:{{.Tag}} {{.Size}}"
