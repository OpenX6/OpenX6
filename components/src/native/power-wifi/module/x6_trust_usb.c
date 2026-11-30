// SPDX-License-Identifier: GPL-2.0-only
/* Opt-in, leased PM8550B empty-battery VCMP adaptation. Never alter system BCL. */
#ifdef X6_TEST
#include "test_shim.h"
#else
#include <linux/module.h>
#include <linux/of.h>
#include <linux/spmi.h>
#include <linux/regmap.h>
#include <linux/delay.h>
#include <linux/kthread.h>
#include <linux/mutex.h>
#include <linux/suspend.h>
#include <linux/reboot.h>
#include <linux/ktime.h>
#endif

static DEFINE_MUTEX(gate_lock);
static struct spmi_device *devices[2];
static struct regmap *maps[2];
static struct task_struct *worker;
static u64 expires;
static bool ready, suspended, stopping, dirty;
static bool active, fault;
module_param(active, bool, 0400);
module_param(fault, bool, 0400);

static int equals(struct regmap *m, unsigned int reg, unsigned int expected)
{
 unsigned int v; int ret=regmap_read(m,reg,&v);
 return ret ? ret : v==expected ? 0 : -EINVAL;
}
/* Diagnostics only: no additional bus I/O, same checks/order/return values. */
static unsigned int diag_stage, diag_primary, diag_batt, diag_reason;
/* 49.827mV/count. Strict <=8 entry; only an already qualified active
 * lease tolerates low empty-terminal excursions <=20 (~0.997V).
 * Native absence flags still gate every userspace renewal. Unknown ADC
 * 127 and any battery-like voltage revoke immediately, no debounce. */
static unsigned int empty_excursions, empty_peak;
static int safe(void)
{
 unsigned int status, batt; int ret;
 diag_primary=diag_batt=~0U; diag_reason=0;
 diag_stage=1; if ((ret=equals(maps[0],0x4744,7))) return ret;
 diag_stage=2; if ((ret=equals(maps[0],0x4746,0x80))) return ret;
 diag_stage=3; if ((ret=equals(maps[1],0x4746,0x80))) return ret;
 diag_stage=4; if ((ret=regmap_read(maps[0],0x4708,&status))) return ret;
 diag_primary=status;
 diag_stage=5; if ((ret=regmap_read(maps[1],0x4776,&batt))) return ret;
 diag_batt=batt; diag_stage=6;
 diag_reason=((status&7)?1:0) | ((batt>(active?20:8))?2:0);
 if (!diag_reason && active && batt>8) {
  if (!empty_excursions) pr_info("x6_trust_usb empty excursion accepted adc=%u active_limit=20 entry_limit=8\n",batt);
  empty_excursions++; if (batt>empty_peak) empty_peak=batt;
 }
 return diag_reason ? -ECANCELED : 0;
}
/* dirty is set BEFORE attempting a write: an error may still have applied it. */
static int restore(void)
{
 int ret;
 if (!dirty) return 0;
 ret=regmap_write(maps[1],0x4744,7);
 if (!ret) ret=equals(maps[1],0x4744,7);
 if (ret) { WRITE_ONCE(fault,true); return ret; }
 dirty=false; WRITE_ONCE(active,false);
 pr_info("x6_trust_usb restored battery VCMP=07 empty_excursions=%u empty_peak=%u\n",empty_excursions,empty_peak);
 return 0;
}
static int lease_set(const char *value, const struct kernel_param *kp)
{
 unsigned int v; int ret=kstrtouint(value,10,&v);
 if (ret || v>1) return -EINVAL;
 mutex_lock(&gate_lock);
 if (!ready || stopping) ret=-ENODEV;
 else if (!v) {
  expires=0; ret=restore(); if (!ret) WRITE_ONCE(fault,false);
 } else if (suspended || fault) ret=-EAGAIN;
 else { expires=ktime_get_boottime_ns()+1500000000ULL; ret=0; }
 mutex_unlock(&gate_lock); return ret;
}
static const struct kernel_param_ops lease_ops={.set=lease_set};
module_param_cb(lease,&lease_ops,NULL,0200);

static int thread(void *unused)
{
 int ret;
 while (!kthread_should_stop()) {
  mutex_lock(&gate_lock);
  if (suspended || stopping || fault || !expires || ktime_get_boottime_ns()>=expires) {
   expires=0; restore();
  } else if ((ret=safe())) {
   expires=0; WRITE_ONCE(fault,true); restore();
   pr_warn("x6_trust_usb guard blocked %d diag_v1 stage=%u reason_mask=%u primary_4708=0x%x battery_4776=0x%x\n",ret,diag_stage,diag_reason,diag_primary,diag_batt);
  } else if (!active) {
   ret=equals(maps[1],0x4744,7);
   if (!ret) {
    dirty=true; ret=regmap_write(maps[1],0x4744,0);
    if (!ret) ret=equals(maps[1],0x4744,0);
   }
   if (ret) { expires=0; WRITE_ONCE(fault,true); restore(); }
   else { WRITE_ONCE(active,true); pr_info("x6_trust_usb active battery VCMP only\n"); }
  } else if (equals(maps[1],0x4744,0)) {
   expires=0; WRITE_ONCE(fault,true); restore();
  }
  mutex_unlock(&gate_lock);
  msleep(100);
 }
 return 0;
}
static int pm_event(struct notifier_block *nb,unsigned long action,void *unused)
{
 int ret=0;
 mutex_lock(&gate_lock);
 switch(action) {
 case PM_SUSPEND_PREPARE: case PM_HIBERNATION_PREPARE: case PM_RESTORE_PREPARE:
  suspended=true; expires=0; ret=restore(); break;
 case PM_POST_SUSPEND: case PM_POST_HIBERNATION: case PM_POST_RESTORE:
  suspended=false; expires=0; break;
 }
 mutex_unlock(&gate_lock);
 return ret ? NOTIFY_BAD : NOTIFY_OK;
}
static struct notifier_block pm_nb={.notifier_call=pm_event};
static int reboot_event(struct notifier_block *nb,unsigned long action,void *unused)
{
 mutex_lock(&gate_lock); stopping=true; expires=0;
 while (restore()) msleep(100);
 mutex_unlock(&gate_lock); return NOTIFY_OK;
}
static struct notifier_block reboot_nb={.notifier_call=reboot_event};

static int __init start(void)
{
 struct device_node *node; int i,ret;
 for (i=0;i<2;i++) {
  node=of_find_node_by_path(i?"/soc/qcom,spmi@c42d000/qcom,pm8550b@7":"/soc/qcom,spmi@c42d000/qcom,pm8550@1");
  if (!node) { ret=-ENODEV; goto fail; }
  devices[i]=spmi_device_from_of(node); of_node_put(node);
  if (IS_ERR_OR_NULL(devices[i])) { devices[i]=NULL; ret=-ENODEV; goto fail; }
  maps[i]=dev_get_regmap(&devices[i]->dev,NULL);
  if (IS_ERR_OR_NULL(maps[i])) { ret=-ENODEV; goto fail; }
  if ((ret=equals(maps[i],0x4704,9)) || (ret=equals(maps[i],0x4705,2)) ||
      (ret=equals(maps[i],0x4744,7)) || (ret=equals(maps[i],0x4746,0x80))) goto fail;
 }
 if ((ret=register_pm_notifier(&pm_nb))) goto fail;
 if ((ret=register_reboot_notifier(&reboot_nb))) goto pm_fail;
 ready=true; worker=kthread_run(thread,NULL,"x6-usb-power");
 if (IS_ERR(worker)) { ret=PTR_ERR(worker); ready=false; goto reboot_fail; }
 pr_info("x6_trust_usb ready; default off; 1500ms renewable lease\n"); return 0;
reboot_fail: unregister_reboot_notifier(&reboot_nb);
pm_fail: unregister_pm_notifier(&pm_nb);
fail:
 for (i=0;i<2;i++) if (devices[i]) { put_device(&devices[i]->dev); devices[i]=NULL; }
 return ret;
}
static void __exit stop(void)
{
 int i;
 mutex_lock(&gate_lock); stopping=true; expires=0; mutex_unlock(&gate_lock);
 kthread_stop(worker);
 unregister_pm_notifier(&pm_nb); unregister_reboot_notifier(&reboot_nb);
 mutex_lock(&gate_lock);
 while (restore()) msleep(100);
 ready=false; mutex_unlock(&gate_lock);
 for (i=0;i<2;i++) put_device(&devices[i]->dev);
}
module_init(start); module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Leased Trust USB Power, PM8550B empty-battery VCMP only");
