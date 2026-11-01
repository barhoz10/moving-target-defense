FROM python:3.12-alpine
WORKDIR /app
COPY build_projection.py /app/build_projection.py
# MASTER_DB lives in a volume mounted ONLY here (the app never mounts it).
# PROJECTION_DB is the password-free data window published to the app.
# READY_MARKER is broker-only (container fs, not a shared volume) so the app
# cannot fake readiness; the healthcheck (`--check`) also re-validates schema.
ENV MASTER_DB=/master/poc_master.sqlite \
    PROJECTION_DB=/projection/poc_v2b_iso.sqlite \
    READY_MARKER=/run/broker/ready
CMD ["python", "/app/build_projection.py"]
