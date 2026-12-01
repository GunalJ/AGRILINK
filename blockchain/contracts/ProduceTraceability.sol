// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title ProduceTraceability
 * @notice Tamper-resistant agricultural produce lifecycle ledger for AgriLink.
 *         Used exclusively for provenance and auditability (never for ML predictions).
 */
contract ProduceTraceability {
    struct TraceEvent {
        string eventType;
        string location;
        bytes32 dataHash;
        uint256 timestamp;
        address recordedBy;
    }

    struct BatchInfo {
        string crop;
        string originLocation;
        uint256 registeredAt;
        address owner;
        bool exists;
    }

    mapping(string => BatchInfo) private batches;
    mapping(string => TraceEvent[]) private batchEvents;

    event BatchRegistered(string indexed batchCode, string crop, string originLocation, uint256 timestamp);
    event TraceEventLogged(
        string indexed batchCode,
        string eventType,
        string location,
        bytes32 dataHash,
        uint256 timestamp
    );

    function registerBatch(
        string calldata batchCode,
        string calldata crop,
        string calldata originLocation
    ) external {
        if (!batches[batchCode].exists) {
            batches[batchCode] = BatchInfo({
                crop: crop,
                originLocation: originLocation,
                registeredAt: block.timestamp,
                owner: msg.sender,
                exists: true
            });
            emit BatchRegistered(batchCode, crop, originLocation, block.timestamp);
        }
    }

    function logTraceEvent(
        string calldata batchCode,
        string calldata eventType,
        string calldata location,
        bytes32 dataHash
    ) external {
        if (!batches[batchCode].exists) {
            batches[batchCode] = BatchInfo({
                crop: "AgriculturalProduce",
                originLocation: location,
                registeredAt: block.timestamp,
                owner: msg.sender,
                exists: true
            });
            emit BatchRegistered(batchCode, "AgriculturalProduce", location, block.timestamp);
        }

        batchEvents[batchCode].push(
            TraceEvent({
                eventType: eventType,
                location: location,
                dataHash: dataHash,
                timestamp: block.timestamp,
                recordedBy: msg.sender
            })
        );

        emit TraceEventLogged(batchCode, eventType, location, dataHash, block.timestamp);
    }

    function getBatchEventCount(string calldata batchCode) external view returns (uint256) {
        return batchEvents[batchCode].length;
    }

    function getBatchEvent(
        string calldata batchCode,
        uint256 index
    )
        external
        view
        returns (
            string memory eventType,
            string memory location,
            bytes32 dataHash,
            uint256 timestamp,
            address recordedBy
        )
    {
        require(index < batchEvents[batchCode].length, "Event index out of bounds");
        TraceEvent storage ev = batchEvents[batchCode][index];
        return (ev.eventType, ev.location, ev.dataHash, ev.timestamp, ev.recordedBy);
    }
}
