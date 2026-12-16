# ALICE S10+ R17 SysIntel

Build target: beyond2lte, based on R14 CameraStability. Read-only root-accessible telemetry via /sys/kernel/alice_sysintel/{version,memory,mm_reclaim}. Native VM counters include all reclaim, not exclusively MGLRU. No change to reclaim policy, clocks, charging drivers or DT source. Keep working boot/DTBO backups. Repository-generated boot image is unverified against the device ROM; do not flash until boot packaging is checked. Camera and Bixby issues are not fixed by this change.

After a compatible boot, check uname -r and read the three sysfs files as root. Compare existing charging and camera behavior with R14.
