const fs = require("fs");
const path = require("path");
const hre = require("hardhat");

async function main() {
  const Factory = await hre.ethers.getContractFactory("ProduceTraceability");
  const contract = await Factory.deploy();
  await contract.waitForDeployment();

  const address = await contract.getAddress();
  console.log("ProduceTraceability deployed to:", address);

  const outDir = path.join(__dirname, "..", "deployments");
  fs.mkdirSync(outDir, { recursive: true });
  const artifact = await hre.artifacts.readArtifact("ProduceTraceability");

  fs.writeFileSync(
    path.join(outDir, "localhost.json"),
    JSON.stringify(
      {
        network: hre.network.name,
        chainId: hre.network.config.chainId || 31337,
        contractAddress: address,
        abi: artifact.abi,
        deployedAt: new Date().toISOString(),
      },
      null,
      2
    )
  );
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
