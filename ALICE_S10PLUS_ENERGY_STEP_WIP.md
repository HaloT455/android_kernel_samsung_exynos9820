# ALice S10+ Energy Aware Cool R2 — experimental

Reference: S8+ ALice_boot_R1.img source commit 8e40d2e56f7b3d67294d07044babf689962fe13f, not LongPlus R2.
Target: beyond2lte Exynos9820. User reports abnormal heat during apps/games on S10+ EGO R1.

- Distinct energy_aware boot-default governor option. The existing Samsung scheduler callbacks, worker, QoS and tunable ABI are reused, not an independent worker port.
- Replace R1 energy_step heuristic with EMS active energy per normalized work, sum per-CPU demand, dual capacity/frequency floors (12.5% and 12%), modeled saturation and 8 ms minimum down pacing.
- Retain bounded proportional fallback only when the native table cannot supply a valid OPP. Existing schedutil and energy_step writes alias to energy_aware for vendor compatibility.
- Disable ALice frequency-only OC for this thermal isolation test; retain native CAL/DT limits, stock boost and thermal protection. No voltage or thermal table modifications.
- Keep target's existing LZ4KD, MGLRU, LMKD/PSI, KernelSU, EROFS and drivers.
- EMS table contains active power, not measured CLKOFF/PWROFF or shared-cluster idle costs. These S8+ mechanisms and Auto OC are NOT ported in R2; do not claim an identical EGO implementation.
- CI checks actual selector C, config, linked symbols and artifacts. Repository-produced boot ramdisk has not been compared with the handset ROM; no physical boot or thermal benefit established. Use matching boot backup and do not flash if incompatible.
