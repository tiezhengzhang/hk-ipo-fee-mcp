# Used by Glama (and anyone) to run the stdio server in a container: docker run -i --rm hk-ipo-fee-mcp
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip install --no-cache-dir . && useradd -m app
USER app
ENTRYPOINT ["hk-ipo-fee-mcp"]
