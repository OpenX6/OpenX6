/* SPDX-License-Identifier: GPL-2.0-only */
/* Kbuild-only assertions: the TEST facade does not claim to provide these. */
#include <linux/module.h>
#include <linux/stddef.h>
#include <linux/sched.h>
#if !defined(__aarch64__) || !defined(__clang__) || __clang_major__ != 17
#error "Use the verified AArch64 Android Clang 17 vendor build"
#endif
#if !defined(CONFIG_CFI_CLANG) || defined(CONFIG_CFI_PERMISSIVE)
#error "Strict target KCFI must remain enabled"
#endif
#if !defined(CONFIG_MODVERSIONS) || !defined(CONFIG_MODULE_UNLOAD)
#error "Target symbol versioning and ordinary unload support are required"
#endif
#if !defined(CONFIG_DYNAMIC_SCS) || !defined(CONFIG_UNWIND_PATCH_PAC_INTO_SCS)
#error "Use the target dynamic SCS configuration"
#endif
_Static_assert(sizeof(struct module) == 1088, "module layout size differs");
_Static_assert(offsetof(struct module, init) == 368, "module init offset differs");
_Static_assert(offsetof(struct module, exit) == 984, "module exit offset differs");
_Static_assert(offsetof(struct task_struct, stack_canary) == 1592,
	       "target canary offset differs");
_Static_assert(sizeof(struct kernel_param) == 40, "parameter layout differs");
_Static_assert(offsetof(struct inode_operations, combine) == 104,
	       "missing X6 BTF-confirmed inode combine callback");
