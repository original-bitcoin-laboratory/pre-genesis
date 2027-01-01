# Original Bitcoin Laboratory — Pre-Genesis (`OBL-NOV08`)

> **Scope.** Experimental laboratory research, in progress and expected to change. It reports what
> published, re-runnable methods find in public material — statistical and machine-verifiable
> findings, graded by their evidence — and draws no conclusion beyond them. Not money, not advice,
> no warranty. Details in [RIGHTS.md](RIGHTS.md).

New here? [`START_HERE.md`](https://github.com/original-bitcoin-laboratory/genesis/blob/main/START_HERE.md) in the `genesis` repository is one screen. Findings by ID: [`FINDINGS-REGISTER.md`](https://github.com/original-bitcoin-laboratory/genesis/blob/main/FINDINGS-REGISTER.md).

Self-contained reconstruction of the **November 15, 2008** Bitcoin pre-release
source witness — the earliest surviving Bitcoin code, predating the launched
network. One of the two editions of the Original Bitcoin Laboratory (the other is
the sibling `genesis` repo, Bitcoin v0.1.0).

> **Status.** The November archive is a *pre-release source witness*: a partial snapshot of the
> ledger and networking layer that does not build standalone. Both findings are recorded in
> `inventory/SOURCE_INVENTORY.md` and `docs/BUILD_RECONSTRUCTION.md`; the profile rule is in
> `profiles/nov08/PROFILE.md`.

## Quick start

The checkout includes both November 2008 archives in `artifacts/nov08/`. Verify
them against `manifests/EXPECTED_CHECKSUMS.json`.

On Linux, macOS, or WSL, run the verifier from the repository root.

```bash
python3 scripts/verify-artifacts.py
```

In Windows PowerShell, run `python scripts/verify-artifacts.py` from the repository root.

`make verify` runs the same check. Set `PYTHON` to select the interpreter for
both `make verify` and `make test`.

If an archive is missing, run `make fetch` to download it from the Satoshi
Nakamoto Institute CDN, then verify it. The registry includes MD5 and SHA-1
from the institute's catalogue and the laboratory's SHA-256.

To extract the verified source and reproduce the compiler result, follow the
[build reconstruction instructions](docs/BUILD_RECONSTRUCTION.md#reproduce-from-a-fresh-checkout).

## Run the tests

From the repository root, use Python 3.10–3.13 to create a virtual environment and
install the test dependencies.

**Bash on Linux, macOS, or WSL**

```bash
python3 -m venv ../pre-genesis-test-env
. ../pre-genesis-test-env/bin/activate
python -m pip install -r requirements-test.txt
make test
```

If Make is unavailable, run `python -m pytest -q tests` in the activated environment.

**Windows PowerShell**

```powershell
python -m venv ..\pre-genesis-test-env
..\pre-genesis-test-env\Scripts\python.exe -m pip install -r requirements-test.txt
..\pre-genesis-test-env\Scripts\python.exe -m pytest -q tests
```

Native Windows runs skip tests that require Bash or Make on Unix. Run the Bash
commands in WSL to include those tests.

The tests validate the checksum registry and its artifact URLs without downloading
the archives. GitHub Actions runs the same suite on Python 3.10–3.13 for pull
requests and pushes to `main`.

## What the November source shows

Read directly from the hash‑verified pre‑release (`inventory/`, and the cross‑edition
[`common/conformance/NOV08_JAN09_DIFF.md`](https://github.com/original-bitcoin-laboratory/common/blob/main/conformance/NOV08_JAN09_DIFF.md)):

- **A different monetary constitution.** `COIN` = 1e6, `CENT` = 1e4 — **no "satoshi"**
  (the 1e8 unit is *genesis*‑born); a **100‑coin** subsidy halving every 100k blocks, a
  15‑minute target, a fixed `1*CENT` fee, and an **exact‑equality** coinbase rule.
- **A different proof‑of‑work.** `nBits` is the required **leading‑zero‑bit count**
  (`MINPROOFOFWORK = 20`, *"ridiculously easy for testing"*) with a primitive ±1‑bit
  retarget — *not* v0.1.0's compact target + proportional retarget.
- **A 5‑file partial witness** — the ledger + networking main loop only; Script, keys,
  db, and the marketplace all first appear in January.

November's constitution is **executed** as a live counterfactual network, **NOV08‑X**
([`genesis/derivatives/nov08x/`](https://github.com/original-bitcoin-laboratory/genesis/tree/main/derivatives/nov08x/)), under strict per‑line
provenance ([`common/nov08x/DESIGN_LEDGER.md`](https://github.com/original-bitcoin-laboratory/common/blob/main/nov08x/DESIGN_LEDGER.md)). This
is **not** recovered runnable Bitcoin — the surviving package cannot build standalone;
NOV08‑X is a provenance‑controlled *completion*, not presented as recovered code.

**It now runs as a live, joinable network.** A public NOV08‑X anchor is currently reachable (availability not guaranteed) — clone the `genesis`
repo and `python -m netnode --chain nov08x --datadir ./data --connect seed.bitcoin-lab.org:18008` to
sync and independently re‑validate its leading‑zero‑bits chain yourself. Experimental, **not money** — no value is assigned;
full invitation in [`genesis/docs/ANNOUNCE.md`](https://github.com/original-bitcoin-laboratory/genesis/blob/main/docs/ANNOUNCE.md).

## Layout

```text
docs/         charter, evidence policy, status
provenance/   whitepaper + provenance sources
manifests/    expected checksums + generated manifests
profiles/     frozen OBL-NOV08 profile
scripts/      acquisition / verification / inventory tooling
artifacts/    tracked November 2008 archives
derivatives/  reserved; the NOV08-X derivative lives in the genesis repository
```

## Boundaries

- `artifacts/` holds acquired historical bytes and is not edited.
- `derivatives/` is reserved here (the NOV08-X derivative lives in the genesis repository); a
  derivative is not described as canonical original code.
- The program-wide roadmap lives in the lab umbrella (`common/ROADMAP.md`);
  see `docs/PROJECT_CHARTER.md` for method and evidence rules.

## License

MIT © 2026–2027 parthod0x — the licence applies to new laboratory material only; historical artifacts
retain their original notices and licences, and the original Bitcoin source retains Satoshi Nakamoto's.
See `LICENSE` for the named copyright holder.

---

**Rights, sourcing and corrections:** see [RIGHTS.md](RIGHTS.md) — what this project uses,
where it comes from, how named people are treated, and how to ask for a correction.

**Tags.** The tags in this repository are annotated but not signed; they are listed and attested in the laboratory's signed tag attestation, <https://bitcoin-lab.org/TAG-ATTESTATION.txt>.
