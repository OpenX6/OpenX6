#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include <errno.h>
typedef uint64_t u64;
#define __init
#define __exit
#define DEFINE_MUTEX(n) int n
#define module_param(...)
#define module_param_cb(...)
#define module_init(...)
#define module_exit(...)
#define MODULE_LICENSE(...)
#define MODULE_DESCRIPTION(...)
#define WRITE_ONCE(a,b) ((a)=(b))
#define pr_info(...) ((void)0)
#define pr_warn(...) ((void)0)
#define IS_ERR(x) false
#define IS_ERR_OR_NULL(x) (!(x))
#define PTR_ERR(x) (-ENODEV)
#define PM_SUSPEND_PREPARE 1
#define PM_HIBERNATION_PREPARE 2
#define PM_RESTORE_PREPARE 3
#define PM_POST_SUSPEND 4
#define PM_POST_HIBERNATION 5
#define PM_POST_RESTORE 6
#define NOTIFY_BAD 1
#define NOTIFY_OK 0
struct device {int id;};
struct spmi_device {struct device dev;};
struct device_node {int id;};
struct regmap {unsigned v[0x4800];int id;};
struct task_struct {int unused;};
struct kernel_param {int unused;};
struct kernel_param_ops {int (*set)(const char *,const struct kernel_param*);};
struct notifier_block {int (*notifier_call)(struct notifier_block*,unsigned long,void*);};
static struct regmap mock_maps[2];
static struct spmi_device mock_devices[2]={{{0}},{{1}}};
static struct device_node mock_nodes[2]={{0},{1}};
static struct task_struct mock_task;
static u64 now;
static unsigned io,fail_at,writes;
static int loop,fail_registration;
static void mutex_lock(int *m){assert(!*m);*m=1;}
static void mutex_unlock(int *m){assert(*m);*m=0;}
static int regmap_read(struct regmap *m,unsigned a,unsigned *v){assert(a<0x4800);if(++io==fail_at)return -EIO;*v=m->v[a];return 0;}
static int regmap_write(struct regmap *m,unsigned a,unsigned v){assert(m->id==1&&a==0x4744&&(v==0||v==7));writes++;m->v[a]=v;if(++io==fail_at)return -EIO;return 0;}
static u64 ktime_get_boottime_ns(void){return now;}
static int kstrtouint(const char *s,int base,unsigned *v){if(!strcmp(s,"0"))*v=0;else if(!strcmp(s,"1"))*v=1;else return -EINVAL;return 0;}
static bool kthread_should_stop(void){return loop++>0;}
static void msleep(int ms){now+=(u64)ms*1000000;}
static struct task_struct *kthread_run(int(*f)(void*),void *arg,const char *name){return &mock_task;}
static int kthread_stop(struct task_struct *t){return 0;}
static struct device_node *of_find_node_by_path(const char *s){return &mock_nodes[strstr(s,"pm8550b")?1:0];}
static struct spmi_device *spmi_device_from_of(struct device_node *n){return &mock_devices[n->id];}
static void of_node_put(struct device_node *n){}
static struct regmap *dev_get_regmap(struct device *d,void *unused){return &mock_maps[d->id];}
static void put_device(struct device *d){}
static int register_pm_notifier(struct notifier_block *nb){return fail_registration==1?-EIO:0;}
static int register_reboot_notifier(struct notifier_block *nb){return fail_registration==2?-EIO:0;}
static int unregister_pm_notifier(struct notifier_block *nb){return 0;}
static int unregister_reboot_notifier(struct notifier_block *nb){return 0;}
