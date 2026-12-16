// SPDX-License-Identifier: GPL-2.0
/*
 * ALICE S10+ read-only SysIntel telemetry.
 * Adapted concept from dream2lte-45 alice-unified kernel/alice_sysintel.c.
 * Native Exynos9820 VM counters; no policy, reclaim hooks or polling.
 */
#include <linux/init.h>
#include <linux/kernel.h>
#include <linux/kobject.h>
#include <linux/sysfs.h>
#include <linux/mm.h>
#include <linux/swap.h>
#include <linux/vmstat.h>

static ssize_t version_show(struct kobject *kobj,
			    struct kobj_attribute *attr, char *buf)
{
	return scnprintf(buf, PAGE_SIZE, "ALICE R17 SysIntel read-only v1\n");
}

static ssize_t memory_show(struct kobject *kobj,
			   struct kobj_attribute *attr, char *buf)
{
	struct sysinfo mem, swap;

	si_meminfo(&mem);
	si_swapinfo(&swap);
	return scnprintf(buf, PAGE_SIZE,
		"page_size=%lu total_pages=%lu free_pages=%lu "
		"swap_total_pages=%lu swap_free_pages=%lu\n",
		(unsigned long)PAGE_SIZE, mem.totalram, mem.freeram,
		swap.totalswap, swap.freeswap);
}

static ssize_t mm_reclaim_show(struct kobject *kobj,
			       struct kobj_attribute *attr, char *buf)
{
	unsigned long events[NR_VM_EVENT_ITEMS];

	all_vm_events(events);
	/* Native cumulative VM events; not exclusive to MGLRU. */
	return scnprintf(buf, PAGE_SIZE,
		"pgscan_kswapd=%lu pgscan_direct=%lu "
		"pgsteal_kswapd=%lu pgsteal_direct=%lu\n",
		events[PGSCAN_KSWAPD], events[PGSCAN_DIRECT],
		events[PGSTEAL_KSWAPD], events[PGSTEAL_DIRECT]);
}

static struct kobj_attribute version_attr = __ATTR(version, 0400, version_show, NULL);
static struct kobj_attribute memory_attr = __ATTR(memory, 0400, memory_show, NULL);
static struct kobj_attribute reclaim_attr = __ATTR(mm_reclaim, 0400, mm_reclaim_show, NULL);

static struct attribute *alice_attrs[] = {
	&version_attr.attr,
	&memory_attr.attr,
	&reclaim_attr.attr,
	NULL,
};

static const struct attribute_group alice_group = {
	.name = "alice_sysintel",
	.attrs = alice_attrs,
};

static int __init alice_sysintel_init(void)
{
	int ret;

	ret = sysfs_create_group(kernel_kobj, &alice_group);
	if (ret)
		pr_warn("ALICE SysIntel: sysfs registration failed: %d\n", ret);
	return ret;
}
late_initcall(alice_sysintel_init);
