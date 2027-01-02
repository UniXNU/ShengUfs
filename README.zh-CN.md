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

<p align="center"><a href="README.md">English</a> | 简体中文</p>

# ShengUfs

高通 SM8550 的 UFS 存储驱动：macOS 与 iOS 从内置闪存启动并写入数据。

本仓库属于 [UniXNU](https://github.com/UniXNU/UniXNU)。要为设备构建系统，请从那里开始。

## 硬件

| 芯片或模块 | 系统 | 设备 |
| --- | --- | --- |
| SM8550 UFS 主控制器（UFSHCI，地址 `0x1d84000`） | macOS 27.3 | sheng |
| 同上 | iOS 27.0.1 | fuxi |

## 功能

- 接管固件保持运行的控制器。最多 32 条命令并行，数据不复制。
- 从 `unixnu` 或 `userdata` 分区中的根镜像发布系统卷。每个块都按签名策略校验。
- 在该分区末尾为 Data 卷提供可读写窗口，由 [RamBlock](https://github.com/UniXNU/RamBlock) 使用。
- 通过 SMMU 实现缓存一致的 DMA。启动时进行测试，测试失败时使用缓存维护操作。
- 闪存支持时启用 Auto-Hibern8 与 WriteBooster。
- 设置 WCN7850 Wi-Fi 的 DMA 窗口与共享 SMMU 中的显示窗口。
- RPMB 传输，以及按名称只读访问其他分区。

## 在构建中使用

```xml
<project name="ShengUfs" path="external/drivers/ShengUfs" remote="unixnu" revision="<commit>" />
```

`products.toml` 中的组件名：`ShengUfs`。构建还需要 `VerifiedRoot` 与 `VirtioMmioBlock`（提供 `VerifiedBlockPolicy.h`）两个项目。

| 板级符号 | 是否必需 | 用途 |
| --- | --- | --- |
| `verified_root_policies`、`verified_root_policy_count` | 是 | 系统卷的签名策略 |
| `boot_progress_poll` | 是，可为空函数 | 在启动阶段的读取中调用 |
| `native_ufs_bus_vote` | 否 | 互连带宽投票，最后一条命令 50 ms 后撤回 |
| `sheng_system_sleeping` | 否 | 睡眠期间非零，此时投票在 2 ms 后撤回 |

`armcpu_spi_attach` 与 `armcpu_spi_mask` 来自 [ArmCpu](https://github.com/UniXNU/ArmCpu)。缺少时驱动使用轮询。

## 选项

| 启动参数 | 取值 | 默认 | 作用 |
| --- | --- | --- | --- |
| `native-ufs-root` | 0、1 | 0 | 1 启动驱动并发布根卷 |
| `data-persist` | 0 至 2 | 0 | Data 窗口：0 关闭，1 只读，2 读写 |
| `log` | 0、1 | 0 | 1 在分区末尾打开日志窗口 |
| `log-reserve` | MiB，最大 16384 | 1024 | 分区末尾保留的空间 |
| `native-ufs-coherent` | 0、1 | 1 | 0 使用缓存维护操作 |
| `native-ufs-wait` | 0 至 2 | 1 | 等待命令的方式：0 定时暂停，1 先轮询后睡眠，2 睡眠 |
| `native-ufs-spin-us` | 微秒 | 200 | 睡眠前的轮询时间 |
| `native-ufs-ah8` | 0 至 1000 ms | 0 | Auto-Hibern8 空闲时间；0 保留固件的寄存器设置 |
| `native-ufs-wb` | 0、1 | 1 | 0 保持 WriteBooster 现有状态 |
| `native-vroot-cache` | MiB | 8 | 哈希表缓存；0 将完整哈希表保留在内存中 |
| `wifi-dma-mib` | 48 至 128 | 96 | Wi-Fi DMA 窗口大小 |

sheng 提供 `kern.unixnu_ufs_ah8` 与 `kern.unixnu_ufs_readv`，可在运行时修改两项设置。

## 源码

| 文件 | 内容 |
| --- | --- |
| `NativeUfs.cpp` | 驱动、板级接口、Data 与日志窗口 |
| `RootCommands.h`、`RootTransportLayout.h` | 命令槽位、SCSI 与查询命令 |
| `RootLayout.h`、`RootPublication.h` | 分区表、根清单、发布 |
| `SmmuTakeover.h`、`WriteBooster.h`、`CompletionWait.h` | SMMU、WriteBooster、等待方式 |

## 检查

```sh
python3 tests/check_root_path_host.py --output /tmp/ufs-tests   # 需要 Homebrew openssl@3
clang++ -std=c++17 tests/SmmuTakeover.cpp -o /tmp/smmu && /tmp/smmu   # 同样适用于 CompletionWait、TransferPoll、WriteBooster
```

## 限制

- 寄存器地址与数据流编号均为 SM8550 的取值。
- 一次安装的整个使用期内应保持同一个 `log-reserve`。更改该值会移动 Data 窗口，系统找不到原有数据。
- 日志窗口需要至少 288 MiB 的保留空间。

## 许可证

[LICENSE](LICENSE) 为 BSD 2-Clause。源文件的 SPDX 头为 BSD-2-Clause-Patent。
