# Rootbit Bench

### [Cloud Pro preview](https://srmessisol.github.io/rootbit-bench/pro.html)

Browser LiteSVM executes up to 256 cases in an isolated worker using the Rootbit Playground runtime pinned by SHA-256. Only CU and writable account data are compared. Local history stores the last 20 summaries without binaries. CI runs the bundled benchmarks on pull requests and publishes p95 deltas in Actions. No payment required.

### Rootbit Cloud · beta

[Launch a GitHub Codespace](https://codespaces.new/SrMessiSOL/rootbit-bench). Sign in and confirm creation. The default container installs Solders and starts the UI on each start. Open **Ports → 8765 → Open in Browser** if necessary. Keep the port private. Pick two trusted binaries and a fixture or click Try SPL Memo for a fresh execution. Export JSON before leaving.

Uploads are processed in a temporary directory in your own GitHub environment. This runner is for trusted programs only. It is not a multi-tenant service. Codespaces usage may cost money. [Stop your workspace](https://github.com/codespaces) to stop compute and delete it when finished to release storage. Download anything needed first.


[Interactive dashboard](https://srmessisol.github.io/rootbit-bench/) · [Reproduced run](https://github.com/SrMessiSOL/rootbit-bench/actions/runs/50744036775)

Memo 4 emitted the message in program logs while Memo 1 did not. All 128 log outputs changed. CI success is a performance check, not a statement of equivalence. Other programs are single-build baselines from Solders 0.29.0.

[Compare builds](https://srmessisol.github.io/rootbit-bench/compare.html) inspects ELF size, code size and fingerprints in your browser. The public Memo demo uses a CI snapshot. To simulate custom builds locally with Python 3.12:

    python -m pip install solders==0.29.0
    python server.py

Use trusted binaries only. The server listens on 127.0.0.1:8765 and runs the CLI in a temporary folder. Stop with Ctrl+C. No remote upload. Reports can contain logs and account hashes. Up to 12 MiB per file, 2,000 fixtures and 90 seconds. This is not a sandbox for untrusted programs.

### CLI · Python 3.12. From the extracted folder:
    
    python prepare.py
    python -m unittest -v
    python bench.py inspect --before memo1.so --after memo4.so --fixtures memo.json --out inspection
    python -m pip install solders==0.29.0
    python bench.py compare --before memo1.so --after memo4.so --fixtures memo.json --limit 0

[First Ubuntu run](https://github.com/SrMessiSOL/rootbit-bench/actions/runs/50743854161). Run python suite.py after compare to repeat Memo and measure four bundled programs.
Compare writes report.json (including logs) and report.html (summary). Status 0 passed, 1 regression, changed output/state or execution error, 2 incomplete. Use a fresh output prefix per run.
Two independent LiteSVM instances, same synthetic address and local payer. Each transaction simulates one instruction without committing state. Optional top-level program (base58) and accounts [{address,lamports,hex,owner}]. Cases have name, group, text or hex and optional keys [{address,writable}], payerSigner. No other signers or custom dependencies. Use trusted binaries only.
Nearest-rank quantiles on paired successes by group. 64 distinct inputs/group here. P99 equals maximum. Logs are captured but excluded from comparison. Memo is primarily a logging program, so review those logs separately. No equivalence proof or mainnet prediction.
Source binaries from https://github.com/LiteSVM/litesvm/tree/main/crates/litesvm/src/programs/elf (spl_memo-1.0.0.so and spl_memo-4.0.0.so). See prepare.py for hashes. SPL Memo is part of Solana Program Library, Apache-2.0. These are test artifacts, not verified deployments.

### Check program changes in a separate repository

Use the following workflow in a repository with trusted builds checked in. Replace PIN with the full reviewed rootbit-bench commit SHA. The workflow uses the base branch fixture to prevent changing the workload along with the candidate. The action compares the two supplied binaries and fails on state or return changes, any transaction errors or a p95 increase beyond the chosen percentage. Program logs are counted separately. A full JSON file stays on the temporary runner. The job summary contains aggregate metrics. Do not upload private raw reports to a public project.

```yaml
name: Compare program builds
on: pull_request
permissions:
  contents: read
jobs:
  compare:
    if: github.event.pull_request.head.repo.full_name == github.repository
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.base.sha }}
          path: before
          persist-credentials: false
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.head.sha }}
          path: after
          persist-credentials: false
      - uses: SrMessiSOL/rootbit-bench@PIN
        with:
          before: before/program.so
          after: after/program.so
          fixtures: before/fixtures.json
          limit: '0'
```
