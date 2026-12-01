# AgriLink Blockchain Traceability Module

AgriLink uses an EVM Solidity smart contract (`contracts/ProduceTraceability.sol`) strictly for **tamper-resistant supply-chain traceability** (never for ML predictions).

## Tracked Lifecycle Events
- `HARVEST`
- `QUALITY_INSPECTION`
- `STORAGE_ENTRY` / `STORAGE_EXIT`
- `TRANSPORT_START` / `TRANSPORT_END`
- `BUYER_PURCHASE`
- `DELIVERY_CONFIRMATION`

## Local Hardhat Deployment
```bash
cd blockchain
npm install
npx hardhat compile
npx hardhat node
# In a second terminal:
npx hardhat run scripts/deploy.js --network localhost
```

Deployment writes `blockchain/deployments/localhost.json`, which `blockchain/services/traceability_service.py` automatically detects to submit real `web3.py` transactions to `ProduceTraceability.sol`. If the local RPC node is stopped, the service falls back seamlessly to a hash-chained cryptographic ledger (`deployments/local_chain_ledger.jsonl`).
