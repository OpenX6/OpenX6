// Temporary, exact-binary research fix. No PMIC or USB writes.
#ifdef HOST_TEST
#include "test_shim.h"
#else
#include <linux/module.h>
#include <linux/kprobes.h>
#include <linux/delay.h>
#include <linux/atomic.h>
#include <linux/errno.h>
#include <linux/sched/task_stack.h>
#endif

static atomic_long_t captured=ATOMIC_LONG_INIT(0),copied=ATOMIC_LONG_INIT(0),delivered=ATOMIC_LONG_INIT(0),errors=ATOMIC_LONG_INIT(0),stale_avoided=ATOMIC_LONG_INIT(0);
static bool ready;
static int get_counter(char *buf,const struct kernel_param *p) { return scnprintf(buf,PAGE_SIZE,"%ld\n",atomic_long_read(p->arg)); }
static const struct kernel_param_ops counter_ops={.get=get_counter};
#define COUNTER(n) module_param_cb(n,&counter_ops,&n,0444)
COUNTER(captured); COUNTER(copied); COUNTER(delivered); COUNTER(errors); COUNTER(stale_avoided);
module_param(ready,bool,0444);

// All 25 opcode-203 callers build a 20-byte request on their own stack.
static bool request_valid(struct pt_regs *r,unsigned long p) {
 unsigned long lo=(unsigned long)task_stack_page(current),hi=lo+THREAD_SIZE;
 return !(p&3) && p>=r->sp+0x40 && p<=r->sp+0x400 && p>=lo && p+20<=hi;
}
static int capture_request(struct kprobe *p,struct pt_regs *r) {
 unsigned long req=r->regs[21];
 // x22's original length has had its final use at +0x68. The original
 // epilogue restores the caller's x22; callees preserve our temporary value.
 if (r->regs[22]==20 && request_valid(r,req) && READ_ONCE(((u32*)req)[2])==0x203) {
  r->regs[22]=req; atomic_long_inc(&captured);
 } else r->regs[22]=0;
 return 0;
}
static int copy_locked(struct kprobe *p,struct pt_regs *r) {
 unsigned long req=r->regs[22];
 if (req && request_valid(r,req) && READ_ONCE(((u32*)req)[2])==0x203 && (s32)r->regs[21]==0) {
  WRITE_ONCE(((u32*)req)[4],READ_ONCE(*(u32*)(r->regs[20]+0x304)));
  atomic_long_inc(&copied);
 }
 return 0;
}
static int disconnected(struct kprobe *p,struct pt_regs *r) {
 unsigned long req=r->regs[21];
 if(r->regs[22]==20 && request_valid(r,req) && READ_ONCE(((u32*)req)[2])==0x203) {
  r->regs[21]=(u32)-ENOTCONN; r->pc+=4; return 1;
 }
 return 0;
}
struct site { struct kprobe kp; unsigned dest,stack,error_offset; u32 expected; };
static int read_result(struct kprobe *p,struct pt_regs *r) {
 struct site *s=container_of(p,struct site,kp);
 s32 rc=(s32)r->regs[0];
 u32 value;
 if(rc<0) {
  r->regs[0]=(unsigned long)(long)rc;
  r->pc=(unsigned long)p->addr-p->offset+s->error_offset;
  atomic_long_inc(&errors); return 1;
 }
 value=READ_ONCE(*(u32*)(r->sp+s->stack));
 // Current cached result is diagnostic only, never substituted.
 if(value!=READ_ONCE(*(u32*)(r->regs[20]+(s->stack==32?0x304:0x2fc)))) atomic_long_inc(&stale_avoided);
 r->regs[s->dest]=value; r->pc+=4;
 atomic_long_inc(&delivered); return 1;
}
static struct site sites[]={
#include "sites.h"
};
static struct kprobe capture={.symbol_name="qti_battery_charger:battery_chg_write",.offset=0x7c,.flags=KPROBE_FLAG_DISABLED,.pre_handler=capture_request};
static struct kprobe snapshot={.symbol_name="qti_battery_charger:battery_chg_write",.offset=0xac,.flags=KPROBE_FLAG_DISABLED,.pre_handler=copy_locked};
static struct kprobe offline={.symbol_name="qti_battery_charger:battery_chg_write",.offset=0x50,.flags=KPROBE_FLAG_DISABLED,.pre_handler=disconnected};
static int registered;
static int get_missed(char *buf,const struct kernel_param *p) {
 unsigned long n=capture.nmissed+snapshot.nmissed+offline.nmissed; int i;
 for(i=0;i<ARRAY_SIZE(sites);i++)n+=sites[i].kp.nmissed;
 return scnprintf(buf,PAGE_SIZE,"%lu\n",n);
}
static const struct kernel_param_ops missed_ops={.get=get_missed};
module_param_cb(missed,&missed_ops,NULL,0444);
static struct kprobe *core[]={&capture,&snapshot,&offline};
static u32 core_op[]={0x2a0003f5,0xaa1303e0,0x2a1f03f5};
static void remove_all(void) {
 int i; ready=false;
 // Remove consumers before producers, letting in-flight handlers finish.
 for(i=registered-1;i>=3;i--) unregister_kprobe(&sites[i-3].kp);
 for(i=(registered<3?registered:3)-1;i>=0;i--) unregister_kprobe(core[i]);
 registered=0;
}
static int __init start(void) {
 int i,rc;
 for(i=0;i<3+ARRAY_SIZE(sites);i++) {
  struct kprobe *p=i<3?core[i]:&sites[i-3].kp;
  u32 expected=i<3?core_op[i]:sites[i-3].expected;
  rc=register_kprobe(p); if(rc)goto fail; registered++;
  if(p->opcode!=expected) { rc=-ESTALE; goto fail; }
 }
 // Producers first. An old x22 is merely a small request length, not a
 // validated stack pointer, and cannot be dereferenced by copy_locked.
 for(i=0;i<3;i++) {rc=enable_kprobe(core[i]);if(rc)goto fail;}
 // Native transaction timeout is 250 jiffies (HZ=250). Drain older requests
 // before any reader consumes a snapshot prepared by these probes.
 msleep(2100);
 for(i=0;i<ARRAY_SIZE(sites);i++) {rc=enable_kprobe(&sites[i].kp);if(rc)goto fail;}
 ready=true;pr_info("x6_query_snapshot: ready 25 readers, thresholds untouched\n");return 0;
fail:remove_all();pr_err("x6_query_snapshot: refused %d\n",rc);return rc;
}
static void __exit stop(void) { remove_all();pr_info("x6_query_snapshot: removed\n"); }
module_init(start);module_exit(stop);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Temporary qti 0x203 result snapshot under native transaction mutex");
