	.text
	.section	.note.gnu.property,"a",@note
	.p2align	3, 0x0
	.word	4
	.word	16
	.word	5
	.asciz	"GNU"
	.word	3221225472
	.word	4
	.word	2
	.word	0
.Lsec_end0:
	.text
	.type	_note_9,@object                 // @_note_9
	.section	.note.Linux,"a",@note
	.p2align	2, 0x0
_note_9:
	.word	6                               // 0x6
	.word	1                               // 0x1
	.word	256                             // 0x100
	.asciz	"Linux"
	.zero	2
	.zero	1
	.zero	3
	.size	_note_9, 24

	.type	_note_10,@object                // @_note_10
	.p2align	2, 0x0
_note_10:
	.word	6                               // 0x6
	.word	4                               // 0x4
	.word	257                             // 0x101
	.asciz	"Linux"
	.zero	2
	.word	0                               // 0x0
	.size	_note_10, 24

	.type	__UNIQUE_ID_vermagic336,@object // @__UNIQUE_ID_vermagic336
	.section	.modinfo,"a",@progbits
__UNIQUE_ID_vermagic336:
	.asciz	"vermagic=6.1.128-perf SMP preempt mod_unload modversions aarch64"
	.size	__UNIQUE_ID_vermagic336, 65

	.type	__UNIQUE_ID_name337,@object     // @__UNIQUE_ID_name337
__UNIQUE_ID_name337:
	.asciz	"name=x6_query_snapshot"
	.size	__UNIQUE_ID_name337, 23

	.type	__this_module,@object           // @__this_module
	.section	.gnu.linkonce.this_module,"aw",@progbits
	.globl	__this_module
	.p2align	6
__this_module:
	.word	0                               // 0x0
	.zero	4
	.zero	16
	.asciz	"x6_query_snapshot\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000"
	.zero	128
	.xword	0
	.xword	0
	.xword	0
	.xword	0
	.xword	0
	.xword	0
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	48
	.xword	0
	.word	0                               // 0x0
	.word	0                               // 0x0
	.xword	0
	.xword	0
	.byte	0                               // 0x0
	.byte	0                               // 0x0
	.byte	0                               // 0x0
	.zero	1
	.word	0                               // 0x0
	.xword	0
	.xword	init_module
	.zero	8
	.zero	80
	.zero	80
	.zero	120
	.xword	0                               // 0x0
	.word	0                               // 0x0
	.zero	4
	.zero	16
	.xword	0
	.xword	0
	.zero	32
	.xword	0
	.xword	0
	.xword	0
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.xword	0
	.word	0                               // 0x0
	.word	0                               // 0x0
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.xword	0
	.xword	0
	.word	0                               // 0x0
	.word	0                               // 0x0
	.xword	0
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.xword	0
	.word	0                               // 0x0
	.word	0                               // 0x0
	.xword	0
	.zero	16
	.zero	16
	.xword	cleanup_module
	.zero	4
	.zero	4
	.xword	0                               // 0x0
	.xword	0                               // 0x0
	.xword	0                               // 0x0
	.xword	0                               // 0x0
	.zero	56
	.size	__this_module, 1088

	.type	____versions,@object            // @____versions
	.section	__versions,"a",@progbits
	.p2align	3, 0x0
____versions:
	.xword	74633019                        // 0x472cf3b
	.asciz	"register_kprobe\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000"
	.xword	344971156                       // 0x148fd794
	.asciz	"enable_kprobe\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000"
	.xword	4188308217                      // 0xf9a482f9
	.asciz	"msleep\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000"
	.xword	2459533016                      // 0x92997ed8
	.asciz	"_printk\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000"
	.xword	2525266310                      // 0x96848186
	.asciz	"scnprintf\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000"
	.xword	323511454                       // 0x1348649e
	.asciz	"alt_cb_patch_nops\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000"
	.xword	3950555629                      // 0xeb78b1ed
	.asciz	"unregister_kprobe\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000"
	.xword	368989012                       // 0x15fe5354
	.asciz	"param_ops_bool\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000"
	.xword	1488725523                      // 0x58bc2613
	.asciz	"module_layout\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000\000"
	.size	____versions, 576

	.type	__UNIQUE_ID_depends338,@object  // @__UNIQUE_ID_depends338
	.section	.modinfo,"a",@progbits
__UNIQUE_ID_depends338:
	.asciz	"depends="
	.size	__UNIQUE_ID_depends338, 9

	.section	".note.GNU-stack","",@progbits
	.addrsig
	.addrsig_sym init_module
	.addrsig_sym cleanup_module
	.addrsig_sym _note_9
	.addrsig_sym _note_10
	.addrsig_sym __UNIQUE_ID_vermagic336
	.addrsig_sym __UNIQUE_ID_name337
	.addrsig_sym ____versions
	.addrsig_sym __UNIQUE_ID_depends338
