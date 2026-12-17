FROM python:3.12-slim

LABEL \
  org.opencontainers.image.title="Ambientika Gateway" \
  org.opencontainers.image.description="Ready-made connections for Ambientika ventilation units: Loxone, openHAB, KNX" \
  org.opencontainers.image.source="https://github.com/ambientika-eu/ambientika-mqtt-bridge" \
  org.opencontainers.image.vendor="Südwind GmbH" \
  org.opencontainers.image.licenses="MIT"

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ambientika_gateway.py knx_link.py i18n.json ./

# The KNX interface keeps the address block of every unit here
VOLUME /data
EXPOSE 8099

HEALTHCHECK --interval=60s --timeout=5s --start-period=20s \
  CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('HTTP_PORT','8099'),timeout=4)" || exit 1

CMD ["python", "ambientika_gateway.py"]
