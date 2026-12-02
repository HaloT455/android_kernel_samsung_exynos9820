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

## R3 Auto OC thermal isolation

User reports R2 usable, with gradual heating while apps run. R3 preserves the R2 active-energy picker and existing thermal policy. CAL exact-rate targets from the prior S10+ driver: 2106000 / 2400000 / 2912000 kHz, conditional on firmware; no voltage edits. Native CAL/DT/stock boost reference is saved before custom OC. Separate PM QoS maximum defaults to the highest valid native OPP; a driver final guard covers DM and rounding. Only energy_aware receives the optional burst. Raw unboosted EMS + RT demand >=80% of native for 2 ms qualifies; <70% rearms. Require four fresh BIG/MID/LITTLE/G3D sensor reads below 60 C, deny missing/invalid sensors. One nominal 40 ms jiffy-resolution burst per demand episode, minimum 240 ms cooldown; independent delayed-work expiry restores native max. No guarantee of hard real-time expiry under workqueue latency. No repeated periodic thermal polling. IO boost max half native, expires after 4 ms at next evaluation. Native QoS/thermal limits and stock voltages unchanged. Thermal readings are SoC sensors, not battery or skin temperature. This is not a full CLKOFF/PWROFF port. No physical boot, performance, or thermal measurements. R2 remains untouched.

Governor also bounds the effective additional schedtune/PART boost over raw EMS + RT to 12.5% of capacity at light load and 6.25% at >=50% raw load. This is an experimental DVFS-only constraint, not a finding that those hints caused the reported heat. Task placement and RT/DL handling remain in the native scheduler. 

## R5 IdleAutoOC — experimental

Base: successful-build R2 IdleFix 2b3faa6; retain both idle fixes. Incorporate R4 OC driver and conservative rearm. Conditional CAL exact-rate targets 2106000 / 2400000 / 2912000 kHz, unchanged nominal 40 ms burst, 240 ms cooldown, 60 C gate, no voltage edits. Preserve R3 bounded boost (12.5% light, 6.25% high), half-native I/O cap and 4 ms expiry on evaluation. Default up pacing capped at 2 ms, down pacing floor reduced to 4 ms; vendor overrides and transition latency still apply. These are experimental tuning choices, not verified battery or performance improvements. No Wi-Fi/Bluetooth driver edits or new idle power model. Preserve original R2 IdleFix branch.

## R6 RaceIdle — experimental

For a genuine raw-load episode at >=80% of native capacity, request the current allowed ceiling during the initial 40 ms rather than rely solely on the active-energy picker; this works even without an extra CAL OPP. Existing thermal/QoS/driver caps and qualified AutoOC admission remain intact. When demand falls or the initial window ends, return to the R5 energy picker and its existing rate limits. No new polling timer, voltage edit, forced suspend, or permanent maximum-frequency policy. Sustained loads use the energy picker; no promise of energy savings without device measurements. This is a local race-to-idle heuristic, not a backport of the latest Linux governor.

## R7 AdaptiveRace — experimental

Adaptive local heuristic using native-normalized raw EMS + RT utilization. Select a 12/20/28/40 ms burst at the start of a genuine heavy-load episode based on peak demand and summed per-core demand. End burst at next evaluation when peak drops below 80%; rearm only when known demand is below 70%. Missing busy samples and threshold oscillation cannot create new episodes. Require at least 120 ms after the scheduled race window before admitting another episode; independent AutoOC gate keeps its own 240 ms cooldown, 60 C SoC entry check and 40 ms nominal expiry. OC demand is asserted only during a qualified race window. Long loads return to the existing energy picker. No new periodic timer, no voltage edit, no app deadline prediction or imported UTIL_EST/UCLAMP/ADPF. Retain both IdleFix patches. Test state-machine boundaries in CI. No physical validation or guaranteed energy benefit.

## R8 UtilIdle — experimental

Native EMS UTIL_EST exists and is already consumed by ml_cpu_util; group enable remains controlled by schedtune.util_est_en. Add fast-up learning from completed activations while retaining EWMA decay. Separate measured PELT + RT for OC/race admission; predicted utilization remains available to normal EGO. Add optional governor-wide/policy utilization bounds in Q10 via energy_aware/alice_util_bounds (two integers, default 0 1024); this is NOT upstream per-task/cgroup UCLAMP or a hard frequency cap. A reduced upper bound blocks race/OC admission; native RT/DL and driver constraints remain. Ignore stale load of CPUs confirmed idle at scheduler evaluation, letting the original CPUIDLE/CPUPM/CAL path handle gating. No forced clock/power-domain changes and no new measured CLKOFF/PWROFF energy table. No guarantee of deeper residency or battery improvement. Keep R7 state machine tests and build symbol checks.

## R9 NativeDiag — diagnostic, not a validated fix

R8 boot log contained panic/reboot and hardlockup diagnostics; corrupted data prevents attributing the first fault. Disable the custom frequency-only OC configuration so all conditional OC and adaptive race-to-idle code is inactive in the built kernel (including R5 conditional boost constraints). Keep Energy Aware, R8 estimator fast-up, governor bounds, idle exclusion, both IdleFix patches and native CAL/CPUPM. No voltage or thermal changes. This isolates the OC/race conditional group, not a single root cause. Host race tests validate dormant source only; do not advertise race as active. R8 remains unchanged. Restore known-good R2 before testing; compare ramdisk/DTB with working ROM. No physical boot verified.

## R10 NativeRace opt-in diagnostic

Base R9 NativeDiag, reported booting by user. Keep custom OC disabled in config; no ACME driver changes. Adaptive race is decoupled from OC, disabled by default, opt-in through energy_aware/alice_native_race (0 or 1), restricted to the four-core boot/little cluster and full utilization bound. No boot-time script or persistence. Measured PELT + RT feeds existing 12/20/28/40 ms adaptive state machine, using normal EMS picker at full normalized demand during window; no direct clock/power/QoS control or extra timers. Native thermal and policy limits apply. Other clusters and disabled mode retain R9 path. This isolates native race only, not proven bootloop repair; do not assume OC was the sole cause. Backup known-good R9 and test at runtime only after successful boot. A reboot restores the default disabled state absent external scripts. No physical validation.

## R11 AutoRace — automatic native diagnostic

User requests no manual runtime activation. Based on R10 source (R10 not yet physically tested), enable the native A55-only race by default after 120 seconds from governor start and only in SYSTEM_RUNNING. This is a kernel initialization guard, not detection of Android boot completion. No extra timer or boot script. Governor restarts reset the guard; the sysfs switch remains available to disable race immediately at the next evaluation. Retain native OPP limits, measured load gating, R9 estimator/idle changes and OC compile-time disabled. A75/M4 retain R9 behavior. This avoids reintroducing the R8 OC group, but is not a proven root-cause fix; R8 log is partly corrupted and CPU6 hardlockup includes scheduler spinlock wait, not proof of hardware OC instability. Build and on-device boot/runtime validation required; backup R9.

## R12 OCRepair — experimental

Enable adaptive race on all three native policies automatically after the existing 120 s governor-start guard and SYSTEM_RUNNING. Reintroduce OC only on A55 (exact CAL 2106000 kHz with nonzero ASV entry); leave A75/M4 at native limits after R8 CPU6 hardlockup. Cap boot QoS at stock OPP, balance missing cpufreq policy reference in QoS notifier, require running system at both OC admission and work execution. Shorten OC to nominal 20 ms with 500 ms cooldown; retain original 60 C four-zone admission check. No voltage edits. Extra A55 OPP is still published at driver init, so this is not guaranteed equivalent to R9 boot initialization; retain R9 recovery boot. Legacy OC-conditional governor constraints become active again, so bootloop root cause remains unconfirmed. Tests and physical validation needed. No claim of full M4/A75 OC restoration.
