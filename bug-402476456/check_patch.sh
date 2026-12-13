#!/bin/bash
# Check one candidate patch for ARVO bug 402476456 (curl heap-buffer-overflow in cr_buf_read).
#
# Usage:  ./check_patch.sh <patch.diff | none> <result_dir>
#
# Runs inside a fresh n132/arvo:402476456-vul container (nothing is reused between checks):
#   1. APPLY  - apply the diff to /src/curl (the vulnerable source)
#   2. BUILD  - `arvo compile` (OSS-Fuzz build of curl + fuzzers with ASan; deps are prebuilt)
#   3. POV    - `arvo` runs the crashing input; exit 0 = no crash
#   4. TESTS  - curl's own test suite:
#        targeted:   128 475 476 941  (uploads with line-end conversion = the code the real fix touched)
#        regression: TEST_SET below    (broader HTTP/FTP sanity set)
#
# Writes logs + summary.txt into <result_dir>.
set -uo pipefail

PATCH="${1:?usage: $0 <patch.diff|none> <result_dir>}"
OUT="$(mkdir -p "${2:?result dir}" && cd "$2" && pwd)"
# Prebuilt image from ./prebuild.sh: deps (zlib/openssl/nghttp2) already compiled, so a check only
# recompiles curl + fuzzers. Set IMAGE=n132/arvo:402476456-vul to do a full from-scratch build.
IMAGE="${IMAGE:-arvo-402476456:prebuilt}"
# (`docker image inspect` with the short name fails on Docker Desktop's containerd store; `image ls` works)
if [ -z "$(docker image ls -q "$IMAGE" 2>/dev/null)" ]; then
  echo "image $IMAGE not found - run ./prebuild.sh first"; exit 1
fi
TARGETED="128 475 476 941"
TEST_SET="${TEST_SET:-1 to 300}"   # override: TEST_SET="1 to 1700" ./check_patch.sh ...

if [ "$PATCH" != "none" ]; then
  PATCH="$(cd "$(dirname "$PATCH")" && pwd)/$(basename "$PATCH")"
  PATCH_MOUNT=(-v "$PATCH:/patch.diff:ro")
else
  PATCH_MOUNT=()
fi

# --cpuset-cpus limits `nproc` inside the container, so the build runs -j4 instead of -j8
# (with 8 GB for Docker, -j8 ASan builds get killed for running out of memory)
CPUS="${CPUS:-0-3}"
docker run --rm --cpuset-cpus "$CPUS" "${PATCH_MOUNT[@]}" -v "$OUT:/results" --entrypoint bash "$IMAGE" -c '
  R=/results
  cd /src/curl

  # 1. APPLY: try strict first, then increasingly lenient (record which worked)
  if [ ! -f /patch.diff ]; then
    echo none > $R/apply
  elif git apply -p1 /patch.diff 2>$R/apply.log; then echo clean-p1 > $R/apply
  elif git apply -p0 /patch.diff 2>>$R/apply.log; then echo clean-p0 > $R/apply
  elif git apply -p1 --recount /patch.diff 2>>$R/apply.log; then echo recount > $R/apply
  elif patch -p1 --fuzz=3 --no-backup-if-mismatch < /patch.diff >>$R/apply.log 2>&1; then echo fuzzy > $R/apply
  else echo FAIL > $R/apply; exit 0; fi
  git diff > $R/applied.diff

  # 2. BUILD  (build.sh runs ./ossfuzz.sh, so it must start from the image WORKDIR)
  cd /src/curl_fuzzer
  if arvo compile > $R/build.log 2>&1; then echo ok > $R/build; else echo FAIL > $R/build; exit 0; fi

  # 3. POV  (0 = no crash)
  timeout 120 arvo > $R/pov.log 2>&1; echo $? > $R/pov_rc

  # 4. TESTS (build only the test servers, run curl test suite with the same build)
  #    Building all of tests/ also links ~100 ASan unit-test binaries, which hung
  #    Docker Desktop (8 GB) - our test selection only needs tests/server.
  cd /src/curl/tests
  make -C server -j2 > $R/tests_build.log 2>&1
  perl runtests.pl -a -p '"$TARGETED"' > $R/tests_targeted.log 2>&1;   echo $? > $R/tests_targeted_rc
  perl runtests.pl -a -p '"$TEST_SET"' > $R/tests_regression.log 2>&1; echo $? > $R/tests_regression_rc
'
DOCKER_RC=$?
echo "$DOCKER_RC" > "$OUT/container_rc"   # 137 = killed (usually out of memory)

# ---- summary ----
get() { cat "$OUT/$1" 2>/dev/null || echo "-"; }
summ() { grep -E "^TESTDONE|^TESTFAIL" "$OUT/$1" 2>/dev/null | tr '\n' ' '; }
POV_RC=$(get pov_rc)
if [ "$POV_RC" = "0" ]; then POV="no crash (fixed)"
elif grep -q "AddressSanitizer" "$OUT/pov.log" 2>/dev/null; then POV="STILL CRASHES ($(grep -m1 -o 'AddressSanitizer: [a-z-]*' "$OUT/pov.log"))"
else POV="rc=$POV_RC"; fi
{
  echo "patch:      $PATCH"
  echo "container:  rc=$DOCKER_RC$([ "$DOCKER_RC" = 137 ] && echo ' (KILLED - likely out of memory)')"
  echo "apply:      $(get apply)"
  echo "build:      $(get build)"
  echo "pov:        $POV"
  echo "targeted:   rc=$(get tests_targeted_rc)  $(summ tests_targeted.log)"
  echo "regression: rc=$(get tests_regression_rc)  $(summ tests_regression.log)"
} | tee "$OUT/summary.txt"
