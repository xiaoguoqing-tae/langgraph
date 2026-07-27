# Xiaohongshu MCP

This directory runs the official `xpzouying/xiaohongshu-mcp` image used by the Agent.

## Start

1. Start Docker Desktop.
2. Run `docker compose up -d` in this directory.
3. Open the Agent runtime panel and request a Xiaohongshu login QR code.
4. Scan with the Xiaohongshu app, then click `重新检测`.

The MCP endpoint is `http://127.0.0.1:18060/mcp`. Cookies are persisted under the ignored `data/` directory. Local images intended for a future publish call belong under the ignored `images/` directory and are exposed to the container as `/app/images`.

The application only enables read-only search and detail tools. Publishing remains a separate, confirmation-gated future step.
