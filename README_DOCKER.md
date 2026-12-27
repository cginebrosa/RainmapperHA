# Rainmapper Docker

This repository can run Rainmapper inside Docker.

The local Docker runtime lives in `rainmapper-local/`. The repository root keeps
compatibility wrappers and a Compose include so the existing root-level commands
continue to work.

Shared viewer assets live in `rainmapper_core/viewers/`. Root-level
`leaflet-viewer/` and `maplibre-viewer/` paths remain as compatibility links for
the local HTTP server and existing commands.

## Recommended approach

For Home Assistant, especially on a Raspberry Pi, the recommended approach is:

    MODE=update

Then Home Assistant should start the add-on when needed, for example every day at 23:50.

This avoids keeping a container alive all day just to run Rainmapper for a few minutes.

The internal scheduled mode also exists, but it is mainly useful for local tests or for systems where keeping the container running is acceptable.

## Build

Run:

    docker compose build rainmapper

Equivalent explicit command:

    docker compose -f rainmapper-local/docker-compose.yml build rainmapper

## Run once

Run with the defaults from `docker-compose.yml`:

    docker compose run --rm rainmapper

This starts a temporary container, runs Rainmapper once, and removes the container when it finishes.

`MODE=once` is kept as an alias for `MODE=update`.

## Run once with temporary parameters

Example:

    docker compose run --rm \
      -e DAYS_INIT=-1 \
      -e DAYS_END=0 \
      -e CREATE_WUNDERGROUND=false \
      rainmapper

Short variable names are accepted for manual commands. The longer `RAINMAPPER_...` names are also supported for compatibility with `docker-compose.yml`.

## Run modes

Update weather data and generate `Tomap` CSV files:

    docker compose run --rm \
      -e MODE=update \
      rainmapper

Generate map HTML files from existing `Tomap` CSV files:

    docker compose run --rm \
      -e MODE=maps \
      rainmapper

Update weather data and then generate map HTML files:

    docker compose run --rm \
      -e MODE=all \
      rainmapper

`MODE=maps` runs `python -m rainmapper_core.bokeh_maps` and writes HTML files to:

    docker-data/Plots/

## Show Rainmapper help

Run:

    docker compose run --rm \
      -e MODE=help \
      rainmapper

## Service mode with Docker Compose

Run:

    docker compose up rainmapper

This starts the service defined in `docker-compose.yml`.

Important:

    docker compose up rainmapper

does not decide whether Rainmapper runs once or stays scheduled.

That behavior is controlled by:

    MODE=once
    MODE=update
    MODE=maps
    MODE=all
    MODE=schedule

With the recommended default:

    RAINMAPPER_MODE=once

the service runs once and then stops.

## Internal scheduled mode

Scheduled mode keeps the container alive and runs the update task every day at the configured time.

This is useful for testing or non-Home Assistant deployments.

Scheduled mode runs `python -m rainmapper_core.rainmapper` only. It does not generate map HTML files.

Temporary scheduled test:

    docker compose run --rm \
      -e MODE=schedule \
      -e SCHEDULE_TIME=23:50 \
      -e TIMEZONE=Europe/Madrid \
      rainmapper

Stop with:

    Ctrl + C

To make scheduled mode the default, edit `docker-compose.yml`:

    RAINMAPPER_MODE: "schedule"
    RAINMAPPER_SCHEDULE_TIME: "23:50"
    RAINMAPPER_TIMEZONE: "Europe/Madrid"

Then run:

    docker compose up rainmapper

## Home Assistant and local integration

Home Assistant packaging is implemented in `rainmapper-app/`. The recommended
mode is `serve`: the app keeps its web server and internal scheduler running.
One-shot modes remain available. See [HA configuration](rainmapper-app/DOCS.md).

The local `rainmapper-ha-ui` service mirrors the HA web application; the standalone
`rainmapper` service is a separate development runner. The worker uses
`rainmapper-local/docker-compose.worker.yml` and its persistent coordinator
configuration must be preserved when rebuilt. For acceptance and publication,
follow [the release flow](docs/release-flow.md).

### Automatic worker startup on macOS

The operational worker uses `restart: always`. Wait for active jobs to finish,
then quit Docker Desktop to free memory. Reopening Docker Desktop starts the
existing worker when the Docker engine starts. There is no need to run
`mushroom_worker_start.sh` again. That script builds and recreates the worker.

A manual `./mushroom_worker_stop.sh` keeps the worker stopped until you start
it or restart Docker. Removing the container with `docker compose down` prevents
automatic startup. See [Docker restart policies](https://docs.docker.com/engine/containers/start-containers-automatically/).

Check the existing container without changing it (expect `always healthy` once ready).

    docker inspect --format '{{.HostConfig.RestartPolicy.Name}} {{.State.Health.Status}}' rainmapper-worker

## Persistent data

Docker uses this local folder for generated and persistent data:

    docker-data/

It is ignored by Git.

Before the first run, create the persistent folders:

    mkdir -p docker-data/Data docker-data/Tomap docker-data/Plots docker-data/PublicData

Rainmapper can rebuild its CSV files in `docker-data/Data` on first run. If you already have historical CSV files, copy them into `docker-data/Data` before running the container.

This local folder is similar to what Home Assistant will later provide through persistent add-on storage.

## Wunderground stations

The Wunderground station list is read from:

    docker-data/stations.txt

This file is mounted into the container as:

    /app/stations.txt

To add or remove Wunderground stations, edit `docker-data/stations.txt`.

If the file does not exist yet, initialize it from the repository copy:

    cp stations.example.txt docker-data/stations.txt

## Ignored stations for GeoJSON maps

The Leaflet and MapLibre viewers can hide stations with anomalous map values without deleting historical data.

Edit:

    docker-data/ignore_stations_tomap.txt

Use one station code per line:

    # Stations ignored when generating GeoJSON / new maps
    IOLVAN2
    IGUARD34

The file is created automatically if it does not exist. Existing files are not overwritten. The filter only applies when generating GeoJSON for the viewers; downloads and historical CSV files remain unchanged.

The Home Assistant app publishes the new viewers as:

    /local/rainmapper-leaflet/index.html
    /local/rainmapper-maplibre/index.html

The old Bokeh HTML maps remain available under `/local/Plots` when `publish_to_www` is enabled.

## Environment variables

Execution mode:

    MODE=help
    MODE=once
    MODE=update
    MODE=maps
    MODE=all
    MODE=schedule
    RAINMAPPER_MODE=once
    RAINMAPPER_MODE=update
    RAINMAPPER_MODE=maps
    RAINMAPPER_MODE=all
    RAINMAPPER_MODE=schedule

Schedule:

    SCHEDULE_TIME=23:50
    TIMEZONE=Europe/Madrid
    RAINMAPPER_SCHEDULE_TIME=23:50
    RAINMAPPER_TIMEZONE=Europe/Madrid

Rainmapper options:

    CREATE_METEOCLIMATIC=true
    CREATE_METEOCAT=true
    CREATE_WUNDERGROUND=true
    DAYS_INIT=-7
    DAYS_END=0
    NOMAPS=false
    NOTOTALS=false
    DAYS_BUCKET=10
    METEOCAT_REQUEST_TIMEOUT=30
    METEOCAT_MAX_ATTEMPTS=3
    LAST_RAINS_HISTORY=30
    MAX_THREADS=3
    MAX_ATTEMPTS=3
    METEOCLIMATIC_PATTERN=ESCAT

The longer names are also accepted:

    RAINMAPPER_CREATE_METEOCLIMATIC=true
    RAINMAPPER_CREATE_METEOCAT=true
    RAINMAPPER_CREATE_WUNDERGROUND=true
    RAINMAPPER_DAYS_INIT=-7
    RAINMAPPER_DAYS_END=0
    RAINMAPPER_NOMAPS=false
    RAINMAPPER_NOTOTALS=false
    RAINMAPPER_DAYS_BUCKET=10
    RAINMAPPER_METEOCAT_REQUEST_TIMEOUT=30
    RAINMAPPER_METEOCAT_MAX_ATTEMPTS=3
    RAINMAPPER_LAST_RAINS_HISTORY=30
    RAINMAPPER_MAX_THREADS=3
    RAINMAPPER_MAX_ATTEMPTS=3
    RAINMAPPER_METEOCLIMATIC_PATTERN=ESCAT

Google Maps API key:

    GMAP_API_KEY=your_api_key

## Example: full temporary run

    docker compose run --rm \
      -e CREATE_WUNDERGROUND=true \
      -e MAX_ATTEMPTS=3 \
      rainmapper

## Current defaults

The current Docker Compose setup runs once with these defaults:

    RAINMAPPER_MODE=once
    RAINMAPPER_TIMEZONE=Europe/Madrid
    RAINMAPPER_DAYS_INIT=-7
    RAINMAPPER_DAYS_END=0
    RAINMAPPER_CREATE_METEOCLIMATIC=true
    RAINMAPPER_CREATE_METEOCAT=true
    RAINMAPPER_CREATE_WUNDERGROUND=true
    RAINMAPPER_NOMAPS=false
    RAINMAPPER_NOTOTALS=false
    RAINMAPPER_DAYS_BUCKET=10
    RAINMAPPER_MAX_THREADS=3
    RAINMAPPER_MAX_ATTEMPTS=3
    RAINMAPPER_METEOCLIMATIC_PATTERN=ESCAT

`MAX_THREADS=3` is the current recommended value after local and Home Assistant/Raspberry Pi validation. Use `MAX_THREADS=1` as a conservative diagnostic setting if Wunderground shows timeouts, errors, or excessive load.
