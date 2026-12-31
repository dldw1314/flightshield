# FlightShield

[Desktop app](https://dldw1314.github.io/flightshield/) · [StudioNet pool](https://explorer-studio.genlayer.com/address/0x94708cd62A9B1883B37984d9640E48766742586E) · [Settlement worker](https://github.com/dldw1314/flightshield/actions/workflows/settle.yml)

A test-token simulation. No insurance, real tickets or live flight outcomes. All six routes are fictional flight instances. A shopper connects a browser wallet, chooses a route and pays 0.001 test GEN plus network fees. The same address receives any transfer. The policy and address are public. My Policies stores references locally and can find policies by UTC purchase date.

## Pooled protection

[FlightPool.py](FlightPool.py) reserves 0.01 test GEN per policy before accepting its premium. Funding is a donation of test tokens with no withdrawal function. One purchase per address, flight and UTC day, at most three per address daily. Multiple wallets can exhaust the pool. Sales stop below one free reserve.

| Delay in minutes | Payout in test GEN |
|---|---:|
| 0–14 | 0 |
| 15–29 | 0.0005 |
| 30–59 | 0.001 |
| 60–119 | 0.0025 |
| 120–179 | 0.005 |
| 180–239 | 0.0075 |
| 240+ or canceled | 0.01 |

## How to reproduce an outcome

At execution, the contract chooses the first default drand round at least 60 seconds ahead (30s period, epoch 1595431050). After the round, validators fetch https://api.drand.sh/public/{round} and use strict equality on the returned randomness. Check the round and seed against the policy. Compute (integer value of the first 12 hexadecimal digits + numeric flight number × 37) modulo 100. Exclusive upper bounds 40, 55, 70, 82, 90, 95, 98 and 100 map to 0, 20, 45, 90, 150, 210, 270 minutes and cancellation. These weights are illustrative. Policies on the same flight in the same round share a result. The API is trusted, with no local BLS verification. Draws can become public before transaction finality.

Anyone can settle. The worker scans due policies every five minutes when scheduled, up to three per run. GitHub may delay runs. An unresolved policy at or beyond draw + 48h refunds the premium on the next settlement, even if a result is available by then. Finality and balance updates can lag. The manual action costs test network fees.

## Development

Use Node with npm install and npm run build. Serve index.html over HTTP. Run python -m unittest test_pool test_schedule for offline tests. pool_ui.py uses desktop Chrome, Playwright and a mock wallet. Run python settlement.py for a read-only queue check. Only --submit sends settlement transactions using an ephemeral StudioNet account. Deployment metadata is in FlightPool.json. Older queue files are historical and are not used by the active app.
## StudioNet run

[Transaction evidence and policy](FlightPool.json) · [Deposit](https://explorer-studio.genlayer.com/transactions/0x2cfcfca8d3c3dccbdad14eda26d3216a38affb0aaf66d8e07d2661cd909a56b4) · [Purchase](https://explorer-studio.genlayer.com/transactions/0xd8943a6c6d738fc5abc410ad81ccd769438f0704f64d9028d5097d2cbb836a1e) · [Settlement](https://explorer-studio.genlayer.com/transactions/0xb776c700ef496eb14966d4c63e024b5e24f1760d3435de087a816bee68a36dcb)

The local Python runner bought FS104 and called settlement. Round 6775092 gave roll 50, a simulated 20-minute delay. The contract transferred 0.0005 test GEN to the buyer and released the 0.01 reserve. Pool funds moved from 0.5 to 0.501 to 0.5005. This run did not rely on the GitHub timer.
