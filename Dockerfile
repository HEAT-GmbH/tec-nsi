FROM python:3.12-slim

WORKDIR /app
COPY tool/ /app/tool/
COPY examples/ /app/examples/

ENV PYTHONPATH=/app/tool
ENV NSI_HOST=0.0.0.0
ENV PORT=8765
ENV NSI_DATA_DIR=/app/data/projects

RUN mkdir -p /app/data/projects
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8765/healthz')" || exit 1

CMD ["python3", "-m", "nsi_tool", "serve", "--host", "0.0.0.0", "--port", "8765"]
