# Hardware qualification • 26 December 2026

Windows, Core i7-7700K, 8 logical processors, 64 GB installed RAM, GTX 1080 Ti 11,264 MiB, driver 582.78. Qwen3 4B Q4_K_M, llama.cpp b13724, Balanced profile. CPU was verified first. Vulkan0 showed real device utilization and a VRAM increase during generation before Auto was enabled. These are observations on this machine, not throughput targets.

## Model measurements

The 14-question DEMO run started after 40 prepared turns. The last 40 messages remained bounded. It included 11 Vulkan synthesis calls, one extra semantic classification, one CPU synthesis and two direct Atlas answers. Counters below describe synthesis, including rejected drafts. First output measures child stdout, not time to the first validated sentence on screen. llama.cpp reports load time and decode rate. Wall time also includes verification, prompt evaluation, shutdown and routing.

| Metric | Vulkan median | Single CPU NPC query |
| --- | ---: | ---: |
| Reported load | 583 ms | 3,410 ms |
| First model output | 2,419 ms | 5,494 ms |
| Decode tokens per second | 78.58 | 8.68 |
| Child lifecycle | 3,062 ms | 8,520 ms |
| Response wall time | 3,099 ms | 8,545 ms |

The first Vulkan turn took 7,985 ms including the uncached file check. Ten direct retrievals in this sample had a median of 14.87 ms. The inventory paraphrase took 230 ms for the initial miss and 5,830 ms overall with one semantic retry. The short CPU/GPU probe produced the correct supplied Anvil address on both devices. The model is loaded per call to release VRAM after each response. An always-resident model was not tested.

## Concurrent load

tests/companion/resources.ps1 sampled Get-Process and nvidia-smi about every 0.3 s. The idle window was 13 s, then 29 s including Vulkan inference on a 40-turn DEMO session and an overlapping browser benchmark. Utilization percentages for processes are normalized across logical processors. GPU readings are system-wide.

| Metric | Idle | During run |
| --- | ---: | ---: |
| GPU median / peak | 4 / 14% | 18 / 100% |
| VRAM median / peak | 4,786 / 4,885 MiB | 6,966 / 8,552 MiB |
| llama child CPU median / peak while sampled | absent | 9.2 / 27.6% |
| llama working set median / peak | absent | 2,260 / 2,901 MiB |
| Oblivion CPU median / peak | 0 / 0.6% | 0 / 0.6% |

Three Edge map samples per window, each 120 animation frames and 25 position requests. The median frame interval was 16.7 ms, p95 16.8 ms across both windows. Position p95 by run was 9.4 / 9.4 / 12.3 ms idle and 7.2 / 8.1 / 12.4 ms during inference. Feed age p95 stayed 0.25 / 0.25 / 0.27 s. Browser task durations were 70 / 54 / 54 ms and 61 / 51 / 54 ms. External map tiles were blocked. These are stationary map results, not a scrolling or combat test.

Oblivion was running but nearly idle. No active gameplay FPS or frame-time capture was available. GPU saturation makes a gameplay slowdown possible. Try Low resource or CPU if the game stutters. Gate 15 requires a comparable active gameplay run before claiming coexistence. No game process was started, modified or controlled.
