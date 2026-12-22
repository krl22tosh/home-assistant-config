#!/usr/bin/env bash
set -euo pipefail

cd "$HOME"
PLUGIN_ZIP="$HOME/Jellyfin.Plugin.DirectCastTV-v1.22.zip"
GAME_ZIP="$HOME/STARFALL-12.16.2-patch.zip"
for file in "$PLUGIN_ZIP" "$GAME_ZIP"; do
  [[ -f "$file" ]] || { echo "Missing $file"; exit 1; }
done
command -v docker >/dev/null
command -v unzip >/dev/null
docker inspect muthur_media_matrix >/dev/null
docker inspect starfall >/dev/null
GAME_DIR=$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project.working_dir" }}' starfall)
[[ -n "$GAME_DIR" && -f "$GAME_DIR/package.json" && -f "$GAME_DIR/server.js" ]] || {
  echo "Cannot locate STARFALL Compose source directory. No changes made."
  exit 1
}
PLUGIN_ROOT="$HOME/docker/jellyfin2/config/plugins"
[[ -d "$PLUGIN_ROOT" ]] || { echo "Missing plugin directory $PLUGIN_ROOT"; exit 1; }
STAMP=$(date +%Y%m%d_%H%M%S)
BACKUP="$HOME/backups/media-starfall-$STAMP"
mkdir -p "$BACKUP"
BUILD=$(mktemp -d "$HOME/directcast-build.XXXXXX")
unzip -q "$PLUGIN_ZIP" -d "$BUILD"
[[ -f "$BUILD/Jellyfin.Plugin.DirectCastTV/Jellyfin.Plugin.DirectCastTV.csproj" ]]
docker run --rm --user "$(id -u):$(id -g)" \
  -e DOTNET_CLI_HOME=/tmp -e NUGET_PACKAGES=/tmp/.nuget/packages \
  -v "$BUILD:/src" -w /src mcr.microsoft.com/dotnet/sdk:10.0 \
  dotnet publish Jellyfin.Plugin.DirectCastTV/Jellyfin.Plugin.DirectCastTV.csproj -c Release -o /src/out
[[ -f "$BUILD/out/Jellyfin.Plugin.DirectCastTV.dll" ]]
echo "Build complete. Backing up deployment to $BACKUP"
tar -czf "$BACKUP/starfall-source.tar.gz" --exclude='./data' --exclude='./node_modules' --exclude='./.git' -C "$GAME_DIR" .
if [[ -d "$GAME_DIR/data" ]]; then
  tar -czf "$BACKUP/starfall-data.tar.gz" -C "$GAME_DIR" data
fi
mkdir -p "$BACKUP/plugins"
shopt -s nullglob
for old in "$PLUGIN_ROOT"/DirectCastTV_*; do
  [[ -d "$old" ]] || continue
  cp -a "$old" "$BACKUP/plugins/"
done
unzip -oq "$GAME_ZIP" -d "$GAME_DIR"
(
  cd "$GAME_DIR"
  docker compose build starfall
  docker compose up -d --no-deps starfall
)
for old in "$PLUGIN_ROOT"/DirectCastTV_*; do
  [[ -d "$old" ]] || continue
  mv "$old" "$BACKUP/$(basename "$old").previous"
done
mkdir -p "$PLUGIN_ROOT/DirectCastTV_1.22.0.0"
cp -a "$BUILD/out/." "$PLUGIN_ROOT/DirectCastTV_1.22.0.0/"
docker restart muthur_media_matrix
echo "Deployment started. Backup: $BACKUP"
echo "Check Jellyfin and STARFALL logs after startup."
docker ps --filter name=muthur_media_matrix --filter name=starfall --format '{{.Names}}  {{.Status}}'
