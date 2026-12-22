FROM python:3.12-slim
WORKDIR /opt/source
COPY README.md LICENSE pyproject.toml requirements.txt *.py ./
COPY demo/ demo/
RUN pip install --no-cache-dir . && mkdir /opt/example && sales-index --demo --db /opt/example/calls.sqlite3
USER 65532:65532
WORKDIR /opt/example
ENTRYPOINT ["sales-mcp", "--db", "/opt/example/calls.sqlite3"]
