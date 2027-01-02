<p align="center">
  <a href="https://github.com/UniXNU/UniXNU">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/UniXNU/UniXNU/main/assets/logo-dark.svg">
      <img alt="UniXNU" src="https://raw.githubusercontent.com/UniXNU/UniXNU/main/assets/logo-light.svg" width="160">
    </picture>
  </a>
</p>

<p align="center">
  <a href="https://unixnu.com"><img alt="Documentation" src="https://img.shields.io/badge/docs-unixnu.com-2A5BD7?logo=readthedocs&logoColor=white"></a>
  <a href="https://t.me/unixnu"><img alt="Telegram" src="https://img.shields.io/badge/Telegram-@unixnu-26A5E4?logo=telegram&logoColor=white"></a>
  <a href="https://discord.gg/n6qdhfYPnP"><img alt="Discord" src="https://img.shields.io/badge/Discord-join-5865F2?logo=discord&logoColor=white"></a>
  <a href="https://github.com/UniXNU/UniXNU"><img alt="Start here" src="https://img.shields.io/badge/start%20here-UniXNU%2FUniXNU-111111?logo=github&logoColor=white"></a>
</p>

<p align="center">English | <a href="README.zh-CN.md">简体中文</a></p>

# ShengUfs

UFS storage driver for the Qualcomm SM8550: macOS and iOS boot from and write to the internal flash.

Part of [UniXNU](https://github.com/UniXNU/UniXNU). To build a system for a device, start there.

## Hardware

| Part | System | Device |
| --- | --- | --- |
| SM8550 UFS host controller (UFSHCI at `0x1d84000`) | macOS 27.3 | sheng |
| The same | iOS 27.0.1 | fuxi |

## What works

- Takes over the controller that the firmware left running. Up to 32 commands run at the same time, without copying data.
- Publishes the system volumes of a root image in the partition `unixnu` or `userdata`. Every block is checked against a signed policy.
- Provides a read-write window for the Data volume at the end of that partition. [RamBlock](https://github.com/UniXNU/RamBlock) uses it.
- Cache-coherent DMA through the SMMU. Start-up tests it and returns to cache maintenance when the test fails.
- Auto-Hibern8 and WriteBooster, when the flash device supports them.
- Sets up the DMA window of the WCN7850 Wi-Fi and the display windows of the shared SMMU.
- RPMB transfers, and read-only access to other partitions by name.

## Use in a build

```xml
<project name="ShengUfs" path="external/drivers/ShengUfs" remote="unixnu" revision="<commit>" />
```

Component name in `products.toml`: `ShengUfs`. The build also needs the projects `VerifiedRoot` and `VirtioMmioBlock` (for `VerifiedBlockPolicy.h`).

| Board symbol | Required | Purpose |
| --- | --- | --- |
| `verified_root_policies`, `verified_root_policy_count` | Yes | Signed policies of the system volumes |
| `boot_progress_poll` | Yes, may be empty | Called during start-up reads |
| `native_ufs_bus_vote` | No | Interconnect votes, taken back 50 ms after the last command |
| `sheng_system_sleeping` | No | Nonzero during sleep; the votes then go back after 2 ms |

`armcpu_spi_attach` and `armcpu_spi_mask` come from [ArmCpu](https://github.com/UniXNU/ArmCpu). Without them the driver polls.

## Options

| Boot argument | Values | Default | Effect |
| --- | --- | --- | --- |
| `native-ufs-root` | 0, 1 | 0 | 1 starts the driver and publishes the root volumes |
| `data-persist` | 0 to 2 | 0 | Data window: 0 off, 1 read only, 2 read-write |
| `log` | 0, 1 | 0 | 1 opens a log window at the end of the partition |
| `log-reserve` | MiB, up to 16384 | 1024 | Space kept free at the end of the partition |
| `native-ufs-coherent` | 0, 1 | 1 | 0 uses cache maintenance |
| `native-ufs-wait` | 0 to 2 | 1 | Wait for a command: 0 timed pauses, 1 poll then sleep, 2 sleep |
| `native-ufs-spin-us` | microseconds | 200 | Polling time before the sleep |
| `native-ufs-ah8` | 0 to 1000 ms | 0 | Auto-Hibern8 idle time; 0 leaves the register as the firmware set it |
| `native-ufs-wb` | 0, 1 | 1 | 0 leaves WriteBooster as it is |
| `native-vroot-cache` | MiB | 8 | Cache for hash tables; 0 keeps the whole tables in memory |
| `wifi-dma-mib` | 48 to 128 | 96 | Size of the Wi-Fi DMA window |

sheng offers `kern.unixnu_ufs_ah8` and `kern.unixnu_ufs_readv` to change two settings at run time.

## Source

| File | Contents |
| --- | --- |
| `NativeUfs.cpp` | Driver, board interface, Data and log windows |
| `RootCommands.h`, `RootTransportLayout.h` | Command slots, SCSI and query commands |
| `RootLayout.h`, `RootPublication.h` | Partition table, root manifest, publication |
| `SmmuTakeover.h`, `WriteBooster.h`, `CompletionWait.h` | SMMU, WriteBooster, waiting |

## Checks

```sh
python3 tests/check_root_path_host.py --output /tmp/ufs-tests   # needs Homebrew openssl@3
clang++ -std=c++17 tests/SmmuTakeover.cpp -o /tmp/smmu && /tmp/smmu   # also CompletionWait, TransferPoll, WriteBooster
```

## Limits

- The register addresses and stream numbers are those of SM8550.
- Keep `log-reserve` for the life of an installation. Another value moves the Data window, and the old data is not found.
- The log needs a reserve of at least 288 MiB.

## License

[LICENSE](LICENSE) is BSD 2-Clause. The source files carry BSD-2-Clause-Patent SPDX headers.
