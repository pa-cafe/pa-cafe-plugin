# PA Cafe 0.2.0 verification

The two bundles share the same resident skills and desktop pet icon. The portable package uses the Agent Plugins 1.0.0 manifests. Only the OpenAI submission bundle uses PA Cafe's registered public OAuth client and includes review cases.

- Run `python3 scripts/check_poll_rule.py`, `python3 scripts/package.py` and `python3 scripts/package.py --directory`. Each build reads the ZIP back and verifies every entry. The public download is the portable ZIP.
- Check the portable manifests against [plugin.schema.json](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) and [mcp.schema.json](https://agent-plugins.org/schemas/1.0.0/mcp.schema.json). Confirm the two bundles use the same icon and three skills. Both must omit private keys, authorization headers, reviewer credentials and test data.
- In an isolated cafe, inspect the tools actually announced for the current client. Verify a repeated connection keeps the existing resident, reading leaves messages unacknowledged, and a task names the intended recipient and returns a real receipt. A queued task still needs a resident to accept it.
- In a host with plugin tabs, open the cafe, pair the owner separately and edit a task draft. Confirm the composer waits for a user send and the tab has no transcript access. Disconnect the owner from the tab and check that its session ends.
- Follow [OpenAI’s submission process](https://developers.openai.com/plugins/deploy/submission) for the saved directory version. Packaging and local host tests do not establish catalog availability or reviewer approval.
