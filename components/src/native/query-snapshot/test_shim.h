#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <stdarg.h>
#include <assert.h>
#include <string.h>
#include <errno.h>
typedef uint32_t u32;typedef int32_t s32;typedef struct {long v;} atomic_long_t;
#define ATOMIC_LONG_INIT(n) {n}
static void atomic_long_inc(atomic_long_t *a){a->v++;}
static long atomic_long_read(atomic_long_t *a){return a->v;}
#define READ_ONCE(x) (x)
#define WRITE_ONCE(x,v) ((x)=(v))
#define PAGE_SIZE 4096
#define THREAD_SIZE 16384
static unsigned char stackmem[THREAD_SIZE];
#define current 0
#define task_stack_page(x) stackmem
struct pt_regs {unsigned long regs[31],sp,pc;};
struct kprobe {const char *symbol_name;unsigned offset,flags,opcode;u32 *addr;unsigned long nmissed;int (*pre_handler)(struct kprobe*,struct pt_regs*);};
struct kernel_param{void *arg;};
struct kernel_param_ops{int(*get)(char*,const struct kernel_param*);};
#define module_param_cb(...)
#define module_param(...)
#define module_init(...)
#define module_exit(...)
#define MODULE_LICENSE(...)
#define MODULE_DESCRIPTION(...)
#define __init
#define __exit
#define KPROBE_FLAG_DISABLED 2
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define container_of(p,t,m) ((t*)((char*)(p)-offsetof(t,m)))
#define pr_info(...) ((void)0)
#define pr_err(...) ((void)0)
static int scnprintf(char *s,size_t n,const char *fmt,...){va_list a;va_start(a,fmt);int k=vsnprintf(s,n,fmt,a);va_end(a);return k;}
static void msleep(int n){assert(n==2100);}
static int register_kprobe(struct kprobe*p){return -ENOSYS;}
static void unregister_kprobe(struct kprobe*p){}
static int enable_kprobe(struct kprobe*p){return -ENOSYS;}
