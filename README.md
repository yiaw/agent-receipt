<p align="center"><img src="assets/logo.svg" alt="agent-receipt logo" width="96"></p>

# agent-receipt

Verifiable work receipts for AI agents: bind the brief, a freshness marker, the result hash, and evidence into a hash chain a third party can audit.

![License MIT](https://img.shields.io/badge/license-MIT-green) ![Python](https://img.shields.io/badge/python-stdlib-blue)

## Install

```bash
pip install git+https://github.com/yiaw/agent-receipt
agent-receipt --help
```

## Why

Agent work is hard to prove. Results go stale and get reused, completion gets claimed without evidence, and work logs can be edited afterwards. A receipt binds what was asked, what was produced, and the evidence, in an order that cannot be quietly rearranged.

## Features

- Brief hash, one-time freshness marker (nonce issued by the task giver, not chosen by the agent), result hash, and evidence in every receipt
- Hash-chained receipts with HMAC signatures
- Audit that flags duplicate markers as replayed stale results and detects edited hashes
- Zero-dependency Python

## Usage

See stale-result detection in one minute, no installation:

```bash
python3 examples/cerita-basi.py
```

Audit the real chain recorded on 12 December 2026 (demo key published on purpose so anyone can re-audit; serious use requires your own secret key):

```bash
python3 -c "import json, agent_receipt as ar; print(ar.audit_chain(json.load(open('examples/rantai-nyata-2026-12-12.json')), key='kunci-demo-bukan-rahasia'))"
# {'ok': True, 'total': 2, 'problems': [], ...}
```

Anchor the chain head in a timestamped public place (a release note, an issue, a post) so anyone can later prove this exact chain already existed then, even without holding the HMAC key. The standalone example re-checks every receipt hash, the sequence, the links, and marker uniqueness before anchoring, and refuses an invalid chain:

```bash
python3 examples/anchor_head.py examples/rantai-nyata-2026-12-12.json --format markdown
python3 examples/anchor_head.py .agent-receipt   # a store directory works too
```

Anchoring proves existence at publication time; it does not by itself prove the HMAC signatures, which need the owner's key to check.

## How it works

Each receipt hashes the brief and result, carries a single-use marker, and links to the previous receipt hash. The CLI rejects reused markers; `audit_chain` re-verifies the whole chain.

## Limitations

A receipt proves integrity and freshness of the record, not that the work itself was good. There are no recorded external users yet; the first real issue is genuinely welcome.

## License

MIT. See [LICENSE](LICENSE).
