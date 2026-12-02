#!/usr/bin/env python3
"""Compile the actual adaptive race helper and exercise admission/expiry."""
import pathlib, subprocess, tempfile
root = pathlib.Path(__file__).resolve().parents[2]
src = (root / "kernel/sched/cpufreq_schedutil.c").read_text()
start = src.index("struct alice_race_state {")
end = src.index("};", start) + 2
helper = src.index("static unsigned int alice_race_budget_ms(")
stop = src.index("#endif /* ALICE_ADAPTIVE_RACE */", helper)
shim = """
#include <stdint.h>
#include <stdbool.h>
#include <assert.h>
typedef uint64_t u64;
#define NSEC_PER_MSEC 1000000ULL
#define MS(n) ((u64)(n) * NSEC_PER_MSEC)
"""
main = """
int main(void) {
 struct alice_race_state r = {0};
 assert(alice_race_budget_ms(79,200)==0);
 assert(alice_race_budget_ms(80,80)==12);
 assert(alice_race_budget_ms(95,95)==20);
 assert(alice_race_budget_ms(80,160)==28);
 assert(alice_race_budget_ms(95,160)==40);
 assert(alice_race_update(&r,MS(1),80,80,true));
 assert(r.until==MS(13) && r.next==MS(133));
 assert(alice_race_update(&r,MS(12),100,200,true));
 assert(!alice_race_update(&r,MS(13),100,200,true));
 assert(!alice_race_update(&r,MS(200),100,200,true));
 assert(!alice_race_update(&r,MS(201),75,75,true));
 assert(!alice_race_update(&r,MS(202),100,200,true));
 assert(!alice_race_update(&r,MS(203),0,0,false));
 assert(!alice_race_update(&r,MS(204),100,200,true));
 assert(!alice_race_update(&r,MS(205),69,69,true));
 assert(alice_race_update(&r,MS(206),100,200,true));
 assert(r.until==MS(246) && r.next==MS(366));
 assert(!alice_race_update(&r,MS(210),60,60,true));
 assert(!alice_race_update(&r,MS(220),100,200,true));
 assert(!alice_race_update(&r,MS(400),100,200,true));
 assert(!alice_race_update(&r,MS(401),0,0,true));
 assert(alice_race_update(&r,MS(402),95,95,true));
 assert(r.until==MS(422));
 return 0;
}
"""
with tempfile.TemporaryDirectory() as t:
 p=pathlib.Path(t)
 (p/"test.c").write_text(shim+src[start:end]+src[helper:stop]+main)
 subprocess.run(["cc","-std=c99","-Wall","-Wextra","-Werror",str(p/"test.c"),"-o",str(p/"test")],check=True)
 subprocess.run([str(p/"test")],check=True)
print("PASS: adaptive budget, early release, expiry, cooldown, hysteresis and missing samples")
