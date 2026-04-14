# MCP Gateway

**The security layer your MCP stack is missing.**

MCP Gateway is a production-ready proxy that sits between AI agents and MCP servers. It authenticates, logs every tool call, enforces rate limits, and gives you full observability into your MCP infrastructure.

## Why MCP Gateway?

- **Zero visibility** into what your AI agents are doing
- **No security** — random GitHub servers running in production
- **Compliance gap** — enterprise teams can't adopt MCP without audit trails

MCP Gateway solves all three.

## Features

- **API Key Authentication** — Per-key permissions and rate limiting
- **Request Logging** — Every call logged with latency, status, and error details
- **Real-time Dashboard API** — Stats by server, by key, by time period
- **Rate Limiting** — Sliding window per-minute and per-day limits
- **Universal Proxy** — Works with any SSE MCP server
- **Audit Trail** — Complete history for compliance

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Start the gateway
python main.py
```

The gateway starts on `http://localhost:8080`. Visit `/docs` for interactive API documentation.

## Configuration

Edit `gateway.yaml` to configure upstream MCP servers:

```yaml
server:
  host: "0.0.0.0"
  port: 8080

database:
  path: "gateway.db"

rate_limits:
  requests_per_minute: 60
  requests_per_day: 10000

servers:
  - name: "filesystem"
    url: "http://localhost:3001"
    transport: "sse"
```

## API Reference

### Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| POST | `/api/keys` | Create API key |
| GET | `/api/keys` | List API keys |
| DELETE | `/api/keys/{id}` | Revoke API key |

### Monitoring

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/stats` | Overall stats (1h/24h/7d/30d) |
| GET | `/api/stats/by-server` | Per-server breakdown |
| GET | `/api/stats/by-key` | Per-key usage |
| GET | `/api/logs` | Paginated call logs |

### Proxy

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/mcp/{server_name}` | Proxy MCP JSON-RPC request |

## Usage Example

```bash
# 1. Create an API key
curl -X POST http://localhost:8080/api/keys \
  -H "Content-Type: application/json" \
  -d '{"name": "my-agent"}'
# Response: { "key": "mgw_abc123...", ... }

# 2. Proxy an MCP request
curl -X POST http://localhost:8080/mcp/filesystem \
  -H "Authorization: Bearer mgw_abc123..." \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc": "2.0", "method": "tools/list", "id": 1}'

# 3. Check stats
curl http://localhost:8080/api/stats?period=24h
```

## Docker

```bash
docker build -t mcp-gateway .
docker run -p 8080:8080 -v ./gateway.yaml:/app/gateway.yaml mcp-gateway
```

## Architecture

```
AI Agent → [MCP Gateway] → MCP Server
                ↓
         SQLite (logs, keys)
                ↓
         Dashboard API
```

## Roadmap

- [ ] Stdio transport support
- [ ] WebSocket proxy
- [ ] Policy engine (allow/deny specific tools)
- [ ] Anomaly detection
- [ ] Stripe billing integration
- [ ] Enterprise SSO/SAML
- [ ] Multi-tenant isolation

## License

MIT
