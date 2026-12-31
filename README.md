# ShengUfs

Qualcomm SM8550 UFS transport and persistent APFS/root storage driver for UniXNU.

- Supports 16 KiB CPU + 4 KiB SMMU hybrid operation, Stage-1 WB-IS coherent DMA, Auto-Hibern8, pipelined multi-slot `readv`, runtime-only UFS WriteBooster flag enablement, non-quarantining QSEE RPMB pass-through (`native_ufs_rpmb_transfer`), 96 MiB coherent WCN7850 Wi-Fi DMA, and 16x64 MiB DPU SMMU slots with per-range `TLBIVA`.

Experimental opt-in: boot argument `native-ufs-store-staged-pipe=1` batches a large contiguous Data-store read that cannot use a direct PRD, using the existing `hostReadRuns` pipeline (up to four 128 KiB runs). Default off; direct-eligible requests, panic reads, writes and flushes are unchanged. The `store_stage_pipe=enabled/batch_attempts` statistic records attempts, not successful simultaneous slots. No hardware result is claimed for this new option.

Build and interface details: [documentation](https://unixnu.com/drivers/sheng-ufs). Component sources and dependencies: [catalog](https://unixnu.com/reference/components).
