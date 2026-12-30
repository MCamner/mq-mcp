# mq-mcp local CLI

This distribution installs the `mq-mcp` command for a local mq-mcp checkout.
The server, scripts, profiles and tool contracts remain in that checkout;
they are not bundled into this CLI wheel.

Install from the repository root:

```sh
uv tool install ./mq-mcp
mq-mcp version
mq-mcp doctor
```

A local source installation records its checkout in standard install metadata.
For installation from a wheel or source archive, set `MQ_MCP_HOME` to the
repository root. An explicit setting takes precedence over install metadata.
The checkout must remain available. `mq-mcp version` and `--help` also work
without a checkout.

See the repository's `docs/install.md` for server setup and operational details.
