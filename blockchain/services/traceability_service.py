"""Web3 blockchain integration for ProduceTraceability.sol with deterministic local EVM ledger fallback."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Dict

from web3 import Web3

from backend.app.config import get_settings
from backend.app.utils.logger import get_logger

logger = get_logger("agrilink.blockchain")

DEPLOYMENTS_DIR = Path(__file__).resolve().parents[1] / "deployments"
LOCALHOST_DEPLOYMENT = DEPLOYMENTS_DIR / "localhost.json"
LOCAL_LEDGER_FILE = DEPLOYMENTS_DIR / "local_chain_ledger.jsonl"
DEFAULT_CONTRACT_ADDRESS = "0x5FbDB2315678afecb367f032d93F642f64180aa3"


def _to_bytes32(hex_hash: str) -> bytes:
    clean = hex_hash[2:] if hex_hash.startswith("0x") else hex_hash
    clean = clean.ljust(64, "0")[:64]
    return bytes.fromhex(clean)


def anchor_event_on_chain(
    batch_code: str,
    event_type: str,
    location: str,
    data_hash: str,
) -> Dict[str, Any]:
    """Anchor a produce traceability event hash onto Hardhat/EVM RPC if reachable,
    or onto a hash-chained local cryptographic ledger if RPC node is offline.
    """
    settings = get_settings()
    contract_address = settings.BLOCKCHAIN_CONTRACT_ADDRESS or DEFAULT_CONTRACT_ADDRESS
    abi = None

    if LOCALHOST_DEPLOYMENT.exists():
        try:
            dep = json.loads(LOCALHOST_DEPLOYMENT.read_text(encoding="utf-8"))
            contract_address = dep.get("contractAddress", contract_address)
            abi = dep.get("abi")
        except Exception:
            abi = None

    # Attempt real Web3 JSON-RPC transaction if node and ABI are available
    if abi:
        try:
            w3 = Web3(Web3.HTTPProvider(settings.BLOCKCHAIN_RPC_URL, request_kwargs={"timeout": 2}))
            if w3.is_connected():
                contract = w3.eth.contract(address=Web3.to_checksum_address(contract_address), abi=abi)
                sender = w3.eth.accounts[0] if w3.eth.accounts else None
                if sender:
                    tx_hash = contract.functions.logTraceEvent(
                        batch_code,
                        event_type,
                        location,
                        _to_bytes32(data_hash),
                    ).transact({"from": sender})
                    receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=10)
                    return {
                        "network": f"evm-rpc-{settings.BLOCKCHAIN_CHAIN_ID}",
                        "contract_address": contract_address,
                        "tx_hash": receipt.transactionHash.hex(),
                        "block_number": int(receipt.blockNumber),
                        "on_chain": True,
                    }
        except Exception as exc:
            logger.info("EVM RPC unavailable (%s); recording into cryptographic chain ledger.", exc)

    # Deterministic cryptographic hash-chained ledger fallback (no network dependency)
    DEPLOYMENTS_DIR.mkdir(parents=True, exist_ok=True)
    prev_hash = "0x" + "0" * 64
    block_num = 1
    if LOCAL_LEDGER_FILE.exists():
        lines = [ln for ln in LOCAL_LEDGER_FILE.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            last = json.loads(lines[-1])
            prev_hash = last["tx_hash"]
            block_num = int(last["block_number"]) + 1

    ts = datetime.now(timezone.utc).isoformat()
    tx_payload = f"{prev_hash}|{block_num}|{batch_code}|{event_type}|{location}|{data_hash}|{ts}"
    tx_hash = "0x" + hashlib.sha256(tx_payload.encode("utf-8")).hexdigest()

    entry = {
        "block_number": block_num,
        "prev_hash": prev_hash,
        "tx_hash": tx_hash,
        "contract_address": contract_address,
        "batch_code": batch_code,
        "event_type": event_type,
        "location": location,
        "data_hash": data_hash,
        "timestamp": ts,
    }
    with open(LOCAL_LEDGER_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

    return {
        "network": "hardhat-local-ledger",
        "contract_address": contract_address,
        "tx_hash": tx_hash,
        "block_number": block_num,
        "on_chain": False,
    }
