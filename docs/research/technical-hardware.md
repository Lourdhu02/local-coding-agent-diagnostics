# Hardware: DGX Spark facts that matter for runs

Checked on 18 December 2026. The tool does not read hardware state ([ADR 0003](../adr/0003-talk-only-to-model-server-address.md)); these facts shape the metadata a run records and what the first table can cover.

## Hardware

[V] https://docs.nvidia.com/dgx/dgx-spark/hardware.html

| Item | Value |
|---|---|
| CPU | 20-core Arm (10 Cortex-X925, 10 Cortex-A725) |
| GPU | Blackwell, 6,144 CUDA cores |
| Memory | 128 GB LPDDR5x unified, 273 GB/s, 256-bit |
| Network | ConnectX-7 with two QSFP ports; 10 GbE; Wi-Fi 7 (line rate not stated on that page) |
| Storage | 1 TB or 4 TB NVMe |
| Model size claim | Up to 200 billion parameters on one unit; 405B on two |

Memory bandwidth, not capacity, limits speed on large models at 128 GB, according to one measurement on a GB10-class box [V] https://github.com/DG1001/local-agentic-coding-24gb. This matters for time limits on tasks: a limit tuned on a fast GPU would cause false timeouts on a Spark. [I]

## Software

[V] https://docs.nvidia.com/dgx/dgx-spark/release-notes.html (latest listed: October 2026 release)

| Item | Value |
|---|---|
| DGX OS | 7.6.0 |
| GPU driver | 580.178.04 |
| CUDA Toolkit | 13.0.3 |
| Kernel | Canonical 7.0.0-1019 (moved from 6.17) |
| Memory changes in 2026 | Better OOM handling with unified memory (July); display reserved memory can drop to 512 MB with no display (October) |

- GB10 is compute capability 12.1 (sm_121); some builds must target 121 rather than 120 [S] https://forums.developer.nvidia.com/t/onnx-runtime-gpu-inference-on-dgx-spark-gx10-build-guide-and-prebuilt-binaries/366157.
- A reported CUDA 13 failure under batch load was fixed by driver 580.173 [S] https://forums.developer.nvidia.com/t/gb10-dgx-spark-cudnn-fe-failure-11-and-cublas-status-internal-error-under-batch-load-fixed-by-driver-580-173/380948.
- A user in playbooks issue #89 ran driver 580.178.04, kernel 7.0.0-1025 and the `vllm/vllm-openai:v0.30.0-aarch64` image [V] https://github.com/NVIDIA/dgx-spark-playbooks/issues/89.
- Most Spark users run vLLM in community containers (spark-vllm-docker, 2,567 stars) or launch through sparkrun (573 stars) [V] https://github.com/eugr/spark-vllm-docker, https://github.com/spark-arena/sparkrun.

## What runs must record

From the above, the hardware and system group in [METHODOLOGY.md](../METHODOLOGY.md#what-every-run-must-record) must include for DGX Spark [I]:

- DGX OS version, driver version, CUDA version, kernel version;
- number of units and, for two units, how they are linked and the parallelism used (tensor or pipeline);
- container image and digest of the server.

## Effect on the first table

- Two units allow models up to about 405B by NVIDIA's own claim [V]. The table can include large mixture-of-experts models that a single consumer GPU cannot run. [I]
- Speed is not reported in the table; time limits per task must be generous and recorded, so a slow setup is not marked as failing. [I]
