#!/bin/bash
# Container entrypoint script for Django applications.
set -e


# Wait for node-start.sh to report that node_modules is populated. Bounded, and
# the marker is left in place on purpose: compose's `depends_on: service_healthy`
# is the real cold-start gate, so a `compose restart django` on its own must not
# block forever waiting for a marker no running node service will re-create.
wait_for_node() {
    if [ "${DEPLOY_ENV}" == "dev" ]; then
        echo "Waiting for node to populate node_modules..."
        for _ in $(seq 30); do
            [ -f .node_complete ] && return 0
            sleep 2
        done
        echo "WARNING: .node_complete not seen after 60s; continuing anyway"
    fi
}

# When in dev, install editable any dev packages checked out into develop-pkgs/.
install_develop_pkgs() {
    if [ "${DEPLOY_ENV}" == "dev" ] && [ -d ./develop-pkgs ]; then
        for d in ./develop-pkgs/*; do
            # Using --no-deps avoids accidentally unlocking other deps.
            # Note: editable_mode=compat is only required for setuptools-based packages.
            # It ensures setuptools writes a .pth path insertion file, which other
            # build systems like Poetry do automatically. Other build systems will
            # ignore this setting.
            if [ -f "${d}/pyproject.toml" ]; then
                pip install --editable "$d" --no-deps --config-settings editable_mode=compat
            fi
        done
    fi
}

wait_for_postgres() {
    echo "Waiting for postgres to start..."
    until nc -z "${DJANGO_DB_HOST?}" "${DJANGO_DB_PORT?}"
    do
        sleep 2
    done
}

django_start() {
    if [ "${DJANGO_SKIP_MIGRATIONS:-no}" != "yes" ]; then
        ./manage.py migrate
    fi
    if [ "${DJANGO_COLLECT_STATIC}" == "yes" ]; then
        ./manage.py collectstatic -c --noinput
    fi
    if [ "${DJANGO_CREATEDEVDATA:-no}" == "yes" ]; then
        ./manage.py createdevdata
    fi
    # exec so the server is PID 1 and receives SIGTERM directly; without it bash
    # holds PID 1, swallows the signal, and shutdown waits for SIGKILL.
    if [ "${DEPLOY_ENV}" == "dev" ]; then
        ./ci/scripts/version-file.sh --deploy || echo "WARNING: version file creation failed"
        exec ./manage.py runserver 0.0.0.0:8000
    else
        exec gunicorn -c /etc/gunicorn/gunicorn.py "${DJANGO_APP_NAME?}.wsgi"
    fi
}

install_develop_pkgs
wait_for_postgres
wait_for_node
django_start
