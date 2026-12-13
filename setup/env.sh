# source this before running oss-crs:  source mentorship/env.sh
export PATH="$HOME/.local/bin:$PATH"
# Separate docker config without Docker Desktop's GPG-backed credsStore (it re-adds it to ~/.docker on every start)
export DOCKER_CONFIG="$HOME/.docker-osscrs"
export DOCKER_HOST="unix://$HOME/.docker/desktop/docker.sock"
