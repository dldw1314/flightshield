# FlightShield | StudioNet flight delay lab

[Open FlightShield](https://dldw1314.github.io/flightshield/) · [Demo contract](https://explorer-studio.genlayer.com/address/0xd37f6B7da9354fC03C3C8A97823326D20e810360)

## Try the public site

Demo is the default. Inspect any deposit and settlement in Explorer without a wallet. To try a transfer use two different test addresses you control. Fund from the first address, enter the second as recipient, and confirm 0.01 test GEN plus fees. New policies are automatically discovered from the two public contract queues. The browser can close after submission. Save the policy key. Check My policies and Claims for progress. Manual settlement remains available after finalization and the hold time.

## Scheduled settlement

[Actions runs](https://github.com/dldw1314/flightshield/actions/workflows/settle.yml) · [New Demo](https://explorer-studio.genlayer.com/address/0xec5Adc007d2068dD77f1C2458d6ad43c1e955091) · [New Live](https://explorer-studio.genlayer.com/address/0x70129996192AEEfA17E7ec967569E4c6A9A34422)

FlightShieldDemoQueue.py and FlightShieldQueue.py index keys at funding. settlement.py scans pages of locked policies every five minutes on a best-effort GitHub Actions schedule. Each run uses a new test account funded by the StudioNet faucet only when work is due. No user key, site token or signing secret is needed. Runs may be delayed or skipped. Up to three per contract are attempted per run. Demo opens after 30 seconds. Live waits for scheduled arrival, rechecks unavailable results after 15 minutes and refunds on expiry. The contract fixes recipients and checks state again. Use Check & settle if delayed. Old contracts and replay records remain manual. The legacy links below identify historical evidence.

FlightShieldDemo.py uses fixed scenarios with separate escrow. FS101 through FS106 cover on-time arrival, 45, 90, 150 and 300 minutes of delay and cancellation. The six [verified runs](demo-results.json) used the Python SDK and a local worker. FS101 had a sponsor balance change beyond the refund. Its original worker flagged a mismatch. The audit records the extra delta separately and checks the actual transfer messages. Demo does not read airport data.

Live flights uses FlightShield.py below. History includes post-arrival replays and a separate offline US simulator. The 6H046 LIVE test was stopped after funding and is not presented as a completed claim. The two contracts have separate storage. Keep the policy key to import a policy on another device.


[Contract](https://explorer-studio.genlayer.com/address/0x831C3Cdb19654727D1113b5548B87F93A8dC4877) · [Airport Authority dataset](https://data.gov.il/datasets/airport_authority/flydata)

Test tokens only. No insurance, premiums, proof of ticket ownership or commercial underwriting. A sponsor locks a separate 0.01 test GEN maximum benefit for a named recipient per policy. The sponsor pays the reserve. A third party may call settle after the scheduled arrival time. The caller pays the network fee. The optional local keeper submits a separate settlement transaction using an ephemeral StudioNet account.

## Contract

- cover(nonce, recipient, carrier, number, scheduled, origin, mode), payable with exactly 10000000000000000 base units. Preserve leading zeros. Use the TLV local scheduled arrival timestamp YYYY-MM-DDTHH:MM:00. The policy key is the lowercase sponsor address, a dash and the nonce.
- LIVE requires at least one hour of lead time, NOT FINAL and no changed estimate. This snapshot says nothing about passenger eligibility or earlier delay history. REPLAY explicitly accepts a past scheduled time within 24 hours and a landed or canceled record. It is funded independently and cannot draw on another policy.
- settle(key) rechecks the exact arrival. Under 60 minutes pays zero. At 60, 120 and 240 minutes the cumulative tiers pay 20%, 50% and 100% respectively. CANCELED pays 100%. The remainder returns to the sponsor. A prior closure rejects repeat settlement.
- policy(key) reads the original query, opening evidence, latest observation, state and accounting. Monetary amounts in contract records are strings in base units. An emitted transfer must be checked separately for delivery.
- GenLayer strict_eq compares status and time after matching carrier, flight number, origin, arrival direction and scheduled local timestamp against a single TLV feed. A changed schedule or missing, ambiguous or unusable record prevents a payout. A new call after expiry returns the full reserve to the sponsor, even if an earlier result could have qualified. Expiry is 12 hours after the later of opening and scheduled arrival. There is no cancellation reversal window.
- Restricted to November through February using UTC+02. Other months and unsupported actual timestamps need a timezone-aware revision. The rolling dataset does not guarantee retention, freshness or permanence. No independent second source. The operator-reported LANDED time is used, not a gate-arrival guarantee.

## Local use

Serve this folder using the restricted loopback server below. StudioNet entries are saved completed replays with explorer links, not live wallet controls. The US simulator uses a separate historical dataset and moves no funds. Run python -B -m unittest for local regression tests. Run python -B build.py with sample.zip to rebuild, or python -B -c "import build; build.render()" to rebuild from cases.json. ui_test.py uses Playwright and Chrome.

The Python StudioNet scripts use genlayer-py 0.19.0. network.json contains the deployment receipt and SHA-256 of the exact source bytes. audit.py reads receipts, saved voting results, policies and current test account balances without sending transactions. Later account activity may change balances. The replay fixtures use fixed dates and will age out of the feed. Do not resend them as current claims. studio.py and replay_chain.py require --send to issue transactions. They use ephemeral accounts and never save private keys.

## Full frontend

Use Python with genlayer-py 0.19.0. Run python -B server.py from this folder and visit http://127.0.0.1:8764/. The public workflow also discovers new policies created through the same contracts locally. No private key is stored. The bundled web client uses genlayer-js 2.0.0. The source is app.mjs and wallet.mjs. Rebuild with esbuild app.mjs --bundle --minify --target=es2022 --platform=browser --outfile=app.js and python -B build.py.

1. Browse Flights. Only NOT FINAL flights without a changed estimate are offered. The feed is periodically refreshed and stale data disables sponsorship. Local display times refer to TLV.
2. Connect a browser wallet. Sponsor for a different recipient and confirm the 0.01 test GEN deposit plus network fee on StudioNet. Save the key after funding. No passenger credentials are needed.
3. My policies lists browser-saved keys. Import a key to see a policy from a different browser. The contract has no global policy index. Disconnect only clears the app session.
4. Scheduled settlement runs independently of the browser. Claims shows closed records.
5. Examples separates historical testnet replays from the offline US simulator. auto-replay.json is a post-arrival run of the keeper. live.json records a separate advance-funded flight. Use python -B verify_live.py auto-replay for independent receipt and balance checks after completion. The audit scripts expect unchanged ephemeral account balances. Original audit.py also assumes no other deposits are active.

Local tests: python -B -m unittest. Browser checks use Python Playwright and Chrome. wallet_test.py uses simulated wallet providers and rejects the final signature. Actual testnet funding uses Python SDK scripts. These fixtures use rolling flight data and specific historical dates.

## Public browser test

[FS104 transfer evidence](actions-evidence.json) | [Actions run](https://github.com/dldw1314/flightshield/actions/runs/52878907158)

Desktop Chrome submitted a StudioNet deposit from the published page with a temporary test signer. After the browser closed, a manual workflow dispatch without a policy key tested automatic discovery and settlement independently of cron timing. The simulated 150-minute delay resulted in a 0.005 test GEN payout and a 0.005 refund, both confirmed by balance changes. GitHub may delay scheduled checks.
