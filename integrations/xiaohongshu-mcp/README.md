# Xiaohongshu MCP

This directory runs the official `xpzouying/xiaohongshu-mcp` image used by the Agent.

## Start

1. Start Docker Desktop.
2. Run `docker compose up -d` in this directory.
3. Open the Agent runtime panel and request a Xiaohongshu login QR code.
4. Scan with the Xiaohongshu app, then click `重新检测`.

The MCP endpoint is `http://127.0.0.1:18060/mcp`. Cookies are persisted under the ignored `data/` directory. Images downloaded for publishing are stored in the ignored `images/` directory and exposed to the container as `/app/images`.

Search and detail calls are read-only. Publishing is exposed separately and is only invoked after the user confirms the final account, copy, and images in the review screen.
