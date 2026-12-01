#!/usr/bin/env python3
"""Compile the actual EMS picker with a minimal host shim and test bounds."""
import pathlib, subprocess, tempfile
root = pathlib.Path(__file__).resolve().parents[2]
src = (root / "kernel/sched/ems/energy.c").read_text()
start = src.index("unsigned int ems_ego_pick_energy_aware(")
end = src.index("#endif /* CONFIG_CPU_FREQ_GOV_ENERGY_AWARE */", start)
shim = r"""
#include <stdint.h>
#include <assert.h>
typedef uint64_t u64;
#define U64_MAX UINT64_MAX
#define min(a,b) ((a)<(b)?(a):(b))
#define min_t(t,a,b) min((t)(a),(t)(b))
#define max_t(t,a,b) ((t)(a)>(t)(b)?(t)(a):(t)(b))
#define div64_u64(a,b) ((a)/(b))
struct energy_state { unsigned long frequency, cap, power; };
struct energy_table { struct energy_state *states; unsigned int nr_states; };
static struct energy_table energy_table[8];
#define per_cpu(a,b) a[b]
static int nr_cpu_ids=8, ready=1;
static int get_energy_table_status(void) { return ready; }
"""
main = r"""
int main(void) {
 struct energy_state states[]={{400,200,10},{800,400,25},{1200,600,50},{1600,800,100}};
 energy_table[0]=(struct energy_table){states,4};
 assert(ems_ego_pick_energy_aware(0,0,800,0,400,1600)==400);
 assert(ems_ego_pick_energy_aware(0,300,800,384,400,1600)==800);
 assert(ems_ego_pick_energy_aware(0,800,800,1024,400,1200)==1200);
 assert(ems_ego_pick_energy_aware(0,0,800,0,800,1200)==800);
 assert(ems_ego_pick_energy_aware(0,400,800,512,1300,1500)==0);
 assert(ems_ego_pick_energy_aware(0,400,800,512,1600,800)==0);
 assert(ems_ego_pick_energy_aware(0,400,0,0,400,1600)==0);
 assert(ems_ego_pick_energy_aware(8,400,800,512,400,1600)==0);
 /* A non-monotonic energy-per-work curve must select a higher efficient OPP. */
 states[2].power=15;
 assert(ems_ego_pick_energy_aware(0,300,800,384,400,1600)==1200);
 assert(ems_ego_pick_energy_aware(0,0,800,0,400,1600)==400);
 ready=0;
 assert(ems_ego_pick_energy_aware(0,400,800,512,400,1600)==0);
 return 0;
}
"""
with tempfile.TemporaryDirectory() as t:
 p=pathlib.Path(t)
 (p/"test.c").write_text(shim+src[start:end]+main)
 subprocess.run(["cc","-std=c99","-Wall","-Wextra",str(p/"test.c"),"-o",str(p/"test")],check=True)
 subprocess.run([str(p/"test")],check=True)
print("PASS: actual EMS picker floor, thermal saturation, invalid model and policy bounds")
