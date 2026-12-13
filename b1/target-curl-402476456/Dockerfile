# ARVO 402476456: curl at 914790336 (2025-03-07) + curl-fuzzer of that date, on an OSS-Fuzz base-builder image.
# WORKDIR is the curl source (not curl_fuzzer) so OSS-CRS treats curl itself as the target repo to patch.
FROM n132/arvo:402476456-vul
COPY build.sh $SRC/build.sh
WORKDIR $SRC/curl
