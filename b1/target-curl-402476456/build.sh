#!/bin/bash -eu
# Same build as ARVO/OSS-Fuzz (ossfuzz.sh builds deps + curl + fuzzers), run from the fuzzer directory.
cd $SRC/curl_fuzzer
./ossfuzz.sh
