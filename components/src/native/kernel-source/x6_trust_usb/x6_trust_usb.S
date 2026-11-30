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
	.section	.init.text,"ax",@progbits
	.globl	init_module                     // -- Begin function init_module
	.p2align	2
	.type	init_module,@function
	.word	917620134                       // @init_module
                                        // 0x36b1c5a6
init_module:
	.cfi_startproc
// %bb.0:
	hint	#25
	.cfi_negate_ra_state
	sub	sp, sp, #96
	.cfi_def_cfa_offset 96
	stp	x29, x30, [sp, #16]             // 16-byte Folded Spill
	str	x25, [sp, #32]                  // 8-byte Folded Spill
	stp	x24, x23, [sp, #48]             // 16-byte Folded Spill
	stp	x22, x21, [sp, #64]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #80]             // 16-byte Folded Spill
	add	x29, sp, #16
	.cfi_def_cfa w29, 80
	.cfi_offset w19, -8
	.cfi_offset w20, -16
	.cfi_offset w21, -24
	.cfi_offset w22, -32
	.cfi_offset w23, -40
	.cfi_offset w24, -48
	.cfi_offset w25, -64
	.cfi_offset w30, -72
	.cfi_offset w29, -80
	.cfi_remember_state
	mrs	x9, SP_EL0
	mov	x24, xzr
	ldr	x9, [x9, #1592]
	mov	w8, #1
	adrp	x21, .L.str.1
	add	x21, x21, :lo12:.L.str.1
	adrp	x22, .L.str.2
	add	x22, x22, :lo12:.L.str.2
	adrp	x20, devices
	add	x20, x20, :lo12:devices
	str	x9, [sp, #8]
	adrp	x23, maps
	add	x23, x23, :lo12:maps
.LBB0_1:                                // =>This Inner Loop Header: Depth=1
	tst	w8, #0x1
	mov	x1, xzr
	csel	x0, x22, x21, ne
	mov	w25, w8
	bl	of_find_node_opts_by_path
	cbz	x0, .LBB0_20
// %bb.2:                               //   in Loop: Header=BB0_1 Depth=1
	bl	spmi_device_from_of
	str	x0, [x20, x24, lsl #3]
	cbz	x0, .LBB0_21
// %bb.3:                               //   in Loop: Header=BB0_1 Depth=1
	cmn	x0, #4095
	b.hs	.LBB0_21
// %bb.4:                               //   in Loop: Header=BB0_1 Depth=1
	mov	x1, xzr
	bl	dev_get_regmap
	mov	w19, #-19
	str	x0, [x23, x24, lsl #3]
	cbz	x0, .LBB0_27
// %bb.5:                               //   in Loop: Header=BB0_1 Depth=1
	cmn	x0, #1, lsl #12                 // =4096
	b.hi	.LBB0_27
// %bb.6:                               //   in Loop: Header=BB0_1 Depth=1
	add	x2, sp, #4
	mov	w1, #18180
	str	wzr, [sp, #4]
	bl	regmap_read
	ldr	w8, [sp, #4]
	cbnz	w0, .LBB0_22
// %bb.7:                               //   in Loop: Header=BB0_1 Depth=1
	cmp	w8, #9
	b.ne	.LBB0_22
// %bb.8:                               //   in Loop: Header=BB0_1 Depth=1
	ldr	x0, [x23, x24, lsl #3]
	add	x2, sp, #4
	mov	w1, #18181
	str	wzr, [sp, #4]
	bl	regmap_read
	ldr	w8, [sp, #4]
	cbnz	w0, .LBB0_23
// %bb.9:                               //   in Loop: Header=BB0_1 Depth=1
	cmp	w8, #2
	b.ne	.LBB0_23
// %bb.10:                              //   in Loop: Header=BB0_1 Depth=1
	ldr	x0, [x23, x24, lsl #3]
	add	x2, sp, #4
	mov	w1, #18244
	str	wzr, [sp, #4]
	bl	regmap_read
	ldr	w8, [sp, #4]
	cbnz	w0, .LBB0_24
// %bb.11:                              //   in Loop: Header=BB0_1 Depth=1
	cmp	w8, #7
	b.ne	.LBB0_24
// %bb.12:                              //   in Loop: Header=BB0_1 Depth=1
	ldr	x0, [x23, x24, lsl #3]
	add	x2, sp, #4
	mov	w1, #18246
	str	wzr, [sp, #4]
	bl	regmap_read
	ldr	w8, [sp, #4]
	cbnz	w0, .LBB0_25
// %bb.13:                              //   in Loop: Header=BB0_1 Depth=1
	cmp	w8, #128
	b.ne	.LBB0_25
// %bb.14:                              //   in Loop: Header=BB0_1 Depth=1
	mov	w8, wzr
	mov	w24, #1
	tbnz	w25, #0, .LBB0_1
// %bb.15:
	adrp	x0, pm_nb
	add	x0, x0, :lo12:pm_nb
	bl	register_pm_notifier
	mov	w19, w0
	cbnz	w0, .LBB0_27
// %bb.16:
	adrp	x0, reboot_nb
	add	x0, x0, :lo12:reboot_nb
	bl	register_reboot_notifier
	mov	w19, w0
	cbnz	w0, .LBB0_19
// %bb.17:
	adrp	x21, ready
	mov	w8, #1
	adrp	x0, thread
	add	x0, x0, :lo12:thread
	adrp	x3, .L.str.3
	add	x3, x3, :lo12:.L.str.3
	mov	x1, xzr
	mov	w2, #-1
	strb	w8, [x21, :lo12:ready]
	bl	kthread_create_on_node
	mov	x19, x0
	cmn	x0, #4095
	b.lo	.LBB0_33
// %bb.18:
	adrp	x8, worker
	adrp	x0, reboot_nb
	add	x0, x0, :lo12:reboot_nb
	strb	wzr, [x21, :lo12:ready]
	str	x19, [x8, :lo12:worker]
	bl	unregister_reboot_notifier
.LBB0_19:
	adrp	x0, pm_nb
	add	x0, x0, :lo12:pm_nb
	bl	unregister_pm_notifier
	b	.LBB0_27
.LBB0_20:
	mov	w19, #-19
	b	.LBB0_27
.LBB0_21:
	mov	w19, #-19
	str	xzr, [x20, x24, lsl #3]
	b	.LBB0_27
.LBB0_22:
	cmp	w8, #9
	b	.LBB0_26
.LBB0_23:
	cmp	w8, #2
	b	.LBB0_26
.LBB0_24:
	cmp	w8, #7
	b	.LBB0_26
.LBB0_25:
	cmp	w8, #128
.LBB0_26:
	mov	w8, #-22
	csel	w8, wzr, w8, eq
	cmp	w0, #0
	csel	w19, w8, w0, eq
.LBB0_27:
	mov	x21, xzr
	mov	w8, #1
.LBB0_28:                               // =>This Inner Loop Header: Depth=1
	ldr	x0, [x20, x21, lsl #3]
	mov	w22, w8
	cbz	x0, .LBB0_30
// %bb.29:                              //   in Loop: Header=BB0_28 Depth=1
	bl	put_device
	str	xzr, [x20, x21, lsl #3]
.LBB0_30:                               //   in Loop: Header=BB0_28 Depth=1
	mov	w8, wzr
	mov	w21, #1
	tbnz	w22, #0, .LBB0_28
.LBB0_31:
	mrs	x8, SP_EL0
	ldr	x8, [x8, #1592]
	ldr	x9, [sp, #8]
	cmp	x8, x9
	b.ne	.LBB0_34
// %bb.32:
	mov	w0, w19
	.cfi_def_cfa wsp, 96
	ldp	x20, x19, [sp, #80]             // 16-byte Folded Reload
	ldp	x22, x21, [sp, #64]             // 16-byte Folded Reload
	ldp	x24, x23, [sp, #48]             // 16-byte Folded Reload
	ldp	x29, x30, [sp, #16]             // 16-byte Folded Reload
	ldr	x25, [sp, #32]                  // 8-byte Folded Reload
	add	sp, sp, #96
	.cfi_def_cfa_offset 0
	hint	#29
	.cfi_negate_ra_state
	.cfi_restore w19
	.cfi_restore w20
	.cfi_restore w21
	.cfi_restore w22
	.cfi_restore w23
	.cfi_restore w24
	.cfi_restore w25
	.cfi_restore w30
	.cfi_restore w29
	ret
.LBB0_33:
	.cfi_restore_state
	mov	x0, x19
	bl	wake_up_process
	adrp	x8, worker
	adrp	x0, .L.str.4
	add	x0, x0, :lo12:.L.str.4
	str	x19, [x8, :lo12:worker]
	bl	_printk
	mov	w19, wzr
	b	.LBB0_31
.LBB0_34:
	bl	__stack_chk_fail
.Lfunc_end0:
	.size	init_module, .Lfunc_end0-init_module
	.cfi_endproc
                                        // -- End function
	.section	.exit.text,"ax",@progbits
	.globl	cleanup_module                  // -- Begin function cleanup_module
	.p2align	2
	.type	cleanup_module,@function
	.word	2772461324                      // @cleanup_module
                                        // 0xa540670c
cleanup_module:
	.cfi_startproc
// %bb.0:
	hint	#25
	.cfi_negate_ra_state
	stp	x29, x30, [sp, #-32]!           // 16-byte Folded Spill
	.cfi_def_cfa_offset 32
	str	x19, [sp, #16]                  // 8-byte Folded Spill
	mov	x29, sp
	.cfi_def_cfa w29, 32
	.cfi_offset w19, -16
	.cfi_offset w30, -24
	.cfi_offset w29, -32
	adrp	x19, gate_lock
	add	x19, x19, :lo12:gate_lock
	mov	x0, x19
	bl	mutex_lock
	adrp	x8, stopping
	mov	w9, #1
	adrp	x10, expires
	mov	x0, x19
	strb	w9, [x8, :lo12:stopping]
	str	xzr, [x10, :lo12:expires]
	bl	mutex_unlock
	adrp	x8, worker
	ldr	x0, [x8, :lo12:worker]
	bl	kthread_stop
	adrp	x0, pm_nb
	add	x0, x0, :lo12:pm_nb
	bl	unregister_pm_notifier
	adrp	x0, reboot_nb
	add	x0, x0, :lo12:reboot_nb
	bl	unregister_reboot_notifier
	mov	x0, x19
	bl	mutex_lock
.LBB1_1:                                // =>This Inner Loop Header: Depth=1
	bl	restore
	cbz	w0, .LBB1_3
// %bb.2:                               //   in Loop: Header=BB1_1 Depth=1
	mov	w0, #100
	bl	msleep
	b	.LBB1_1
.LBB1_3:
	adrp	x8, ready
	adrp	x0, gate_lock
	add	x0, x0, :lo12:gate_lock
	strb	wzr, [x8, :lo12:ready]
	bl	mutex_unlock
	adrp	x19, devices
	add	x19, x19, :lo12:devices
	ldr	x0, [x19]
	bl	put_device
	ldr	x0, [x19, #8]
	bl	put_device
	.cfi_def_cfa wsp, 32
	ldr	x19, [sp, #16]                  // 8-byte Folded Reload
	ldp	x29, x30, [sp], #32             // 16-byte Folded Reload
	.cfi_def_cfa_offset 0
	hint	#29
	.cfi_negate_ra_state
	.cfi_restore w19
	.cfi_restore w30
	.cfi_restore w29
	ret
.Lfunc_end1:
	.size	cleanup_module, .Lfunc_end1-cleanup_module
	.cfi_endproc
                                        // -- End function
	.text
	.p2align	2                               // -- Begin function lease_set
	.type	lease_set,@function
	.word	1677361052                      // @lease_set
                                        // 0x63fa7f9c
lease_set:
	.cfi_startproc
// %bb.0:
	hint	#25
	.cfi_negate_ra_state
	sub	sp, sp, #64
	.cfi_def_cfa_offset 64
	stp	x29, x30, [sp, #16]             // 16-byte Folded Spill
	str	x21, [sp, #32]                  // 8-byte Folded Spill
	stp	x20, x19, [sp, #48]             // 16-byte Folded Spill
	add	x29, sp, #16
	.cfi_def_cfa w29, 48
	.cfi_offset w19, -8
	.cfi_offset w20, -16
	.cfi_offset w21, -32
	.cfi_offset w30, -40
	.cfi_offset w29, -48
	.cfi_remember_state
	mrs	x8, SP_EL0
	mov	x2, sp
	ldr	x8, [x8, #1592]
	mov	w1, #10
	str	x8, [sp, #8]
	str	wzr, [sp]
	bl	kstrtouint
	mov	w19, #-22
	cbnz	w0, .LBB2_6
// %bb.1:
	ldr	w8, [sp]
	cmp	w8, #1
	b.hi	.LBB2_6
// %bb.2:
	adrp	x0, gate_lock
	add	x0, x0, :lo12:gate_lock
	bl	mutex_lock
	adrp	x8, ready
	ldrb	w8, [x8, :lo12:ready]
	cmp	w8, #1
	b.ne	.LBB2_4
// %bb.3:
	adrp	x8, stopping
	ldrb	w8, [x8, :lo12:stopping]
	tbz	w8, #0, .LBB2_8
.LBB2_4:
	mov	w19, #-19
.LBB2_5:
	adrp	x0, gate_lock
	add	x0, x0, :lo12:gate_lock
	bl	mutex_unlock
.LBB2_6:
	mrs	x8, SP_EL0
	ldr	x8, [x8, #1592]
	ldr	x9, [sp, #8]
	cmp	x8, x9
	b.ne	.LBB2_20
// %bb.7:
	mov	w0, w19
	.cfi_def_cfa wsp, 64
	ldp	x20, x19, [sp, #48]             // 16-byte Folded Reload
	ldp	x29, x30, [sp, #16]             // 16-byte Folded Reload
	ldr	x21, [sp, #32]                  // 8-byte Folded Reload
	add	sp, sp, #64
	.cfi_def_cfa_offset 0
	hint	#29
	.cfi_negate_ra_state
	.cfi_restore w19
	.cfi_restore w20
	.cfi_restore w21
	.cfi_restore w30
	.cfi_restore w29
	ret
.LBB2_8:
	.cfi_restore_state
	ldr	w8, [sp]
	cbz	w8, .LBB2_12
// %bb.9:
	adrp	x8, suspended
	mov	w19, #-11
	ldrb	w8, [x8, :lo12:suspended]
	tbnz	w8, #0, .LBB2_5
// %bb.10:
	adrp	x8, fault
	ldrb	w8, [x8, :lo12:fault]
	cbnz	w8, .LBB2_5
// %bb.11:
	mov	w0, #1
	bl	ktime_get_with_offset
	mov	w8, #12032
	adrp	x9, expires
	movk	w8, #22888, lsl #16
	mov	w19, wzr
	add	x8, x0, x8
	str	x8, [x9, :lo12:expires]
	b	.LBB2_5
.LBB2_12:
	adrp	x20, dirty
	adrp	x9, expires
	ldrb	w8, [x20, :lo12:dirty]
	str	xzr, [x9, :lo12:expires]
	cmp	w8, #1
	b.ne	.LBB2_19
// %bb.13:
	adrp	x21, maps+8
	mov	w1, #18244
	mov	w2, #7
	ldr	x0, [x21, :lo12:maps+8]
	bl	regmap_write
	cbz	w0, .LBB2_15
// %bb.14:
	adrp	x8, fault
	mov	w9, #1
	mov	w19, w0
	strb	w9, [x8, :lo12:fault]
	b	.LBB2_5
.LBB2_15:
	ldr	x0, [x21, :lo12:maps+8]
	add	x2, sp, #4
	mov	w1, #18244
	str	wzr, [sp, #4]
	bl	regmap_read
	ldr	w8, [sp, #4]
	cbnz	w0, .LBB2_17
// %bb.16:
	cmp	w8, #7
	b.eq	.LBB2_18
.LBB2_17:
	adrp	x9, fault
	mov	w10, #1
	cmp	w8, #7
	mov	w8, #-22
	csel	w8, wzr, w8, eq
	cmp	w0, #0
	csel	w19, w8, w0, eq
	strb	w10, [x9, :lo12:fault]
	b	.LBB2_5
.LBB2_18:
	adrp	x8, active
	adrp	x9, empty_excursions
	adrp	x10, empty_peak
	strb	wzr, [x20, :lo12:dirty]
	adrp	x0, .L.str
	add	x0, x0, :lo12:.L.str
	strb	wzr, [x8, :lo12:active]
	ldr	w1, [x9, :lo12:empty_excursions]
	ldr	w2, [x10, :lo12:empty_peak]
	bl	_printk
.LBB2_19:
	adrp	x8, fault
	mov	w19, wzr
	strb	wzr, [x8, :lo12:fault]
	b	.LBB2_5
.LBB2_20:
	bl	__stack_chk_fail
.Lfunc_end2:
	.size	lease_set, .Lfunc_end2-lease_set
	.cfi_endproc
                                        // -- End function
	.p2align	2                               // -- Begin function restore
	.type	restore,@function
restore:                                // @restore
	.cfi_startproc
// %bb.0:
	hint	#25
	.cfi_negate_ra_state
	sub	sp, sp, #48
	.cfi_def_cfa_offset 48
	stp	x29, x30, [sp, #16]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #32]             // 16-byte Folded Spill
	add	x29, sp, #16
	.cfi_def_cfa w29, 32
	.cfi_offset w19, -8
	.cfi_offset w20, -16
	.cfi_offset w30, -24
	.cfi_offset w29, -32
	.cfi_remember_state
	mrs	x8, SP_EL0
	adrp	x19, dirty
	ldr	x8, [x8, #1592]
	str	x8, [sp, #8]
	ldrb	w8, [x19, :lo12:dirty]
	cmp	w8, #1
	b.ne	.LBB3_6
// %bb.1:
	adrp	x20, maps+8
	mov	w1, #18244
	mov	w2, #7
	ldr	x0, [x20, :lo12:maps+8]
	bl	regmap_write
	cbnz	w0, .LBB3_4
// %bb.2:
	ldr	x0, [x20, :lo12:maps+8]
	add	x2, sp, #4
	mov	w1, #18244
	str	wzr, [sp, #4]
	bl	regmap_read
	ldr	w9, [sp, #4]
	mov	w10, #-22
	mov	w8, w0
	cmp	w9, #7
	csel	w10, wzr, w10, eq
	cmp	w0, #0
	csel	w0, w10, w0, eq
	cbnz	w8, .LBB3_4
// %bb.3:
	cmp	w9, #7
	b.eq	.LBB3_5
.LBB3_4:
	adrp	x8, fault
	mov	w9, #1
	strb	w9, [x8, :lo12:fault]
	b	.LBB3_7
.LBB3_5:
	adrp	x8, active
	adrp	x9, empty_excursions
	adrp	x10, empty_peak
	strb	wzr, [x19, :lo12:dirty]
	adrp	x0, .L.str
	add	x0, x0, :lo12:.L.str
	strb	wzr, [x8, :lo12:active]
	ldr	w1, [x9, :lo12:empty_excursions]
	ldr	w2, [x10, :lo12:empty_peak]
	bl	_printk
.LBB3_6:
	mov	w0, wzr
.LBB3_7:
	mrs	x8, SP_EL0
	ldr	x8, [x8, #1592]
	ldr	x9, [sp, #8]
	cmp	x8, x9
	b.ne	.LBB3_9
// %bb.8:
	.cfi_def_cfa wsp, 48
	ldp	x20, x19, [sp, #32]             // 16-byte Folded Reload
	ldp	x29, x30, [sp, #16]             // 16-byte Folded Reload
	add	sp, sp, #48
	.cfi_def_cfa_offset 0
	hint	#29
	.cfi_negate_ra_state
	.cfi_restore w19
	.cfi_restore w20
	.cfi_restore w30
	.cfi_restore w29
	ret
.LBB3_9:
	.cfi_restore_state
	bl	__stack_chk_fail
.Lfunc_end3:
	.size	restore, .Lfunc_end3-restore
	.cfi_endproc
                                        // -- End function
	.p2align	2                               // -- Begin function thread
	.type	thread,@function
	.word	2314953021                      // @thread
                                        // 0x89fb613d
thread:
	.cfi_startproc
// %bb.0:
	hint	#25
	.cfi_negate_ra_state
	sub	sp, sp, #128
	.cfi_def_cfa_offset 128
	stp	x29, x30, [sp, #32]             // 16-byte Folded Spill
	stp	x28, x27, [sp, #48]             // 16-byte Folded Spill
	stp	x26, x25, [sp, #64]             // 16-byte Folded Spill
	stp	x24, x23, [sp, #80]             // 16-byte Folded Spill
	stp	x22, x21, [sp, #96]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #112]            // 16-byte Folded Spill
	add	x29, sp, #32
	.cfi_def_cfa w29, 96
	.cfi_offset w19, -8
	.cfi_offset w20, -16
	.cfi_offset w21, -24
	.cfi_offset w22, -32
	.cfi_offset w23, -40
	.cfi_offset w24, -48
	.cfi_offset w25, -56
	.cfi_offset w26, -64
	.cfi_offset w27, -72
	.cfi_offset w28, -80
	.cfi_offset w30, -88
	.cfi_offset w29, -96
	.cfi_remember_state
	mrs	x8, SP_EL0
	ldr	x8, [x8, #1592]
	stur	x8, [x29, #-8]
	bl	kthread_should_stop
	tbz	w0, #0, .LBB4_3
.LBB4_1:
	mrs	x8, SP_EL0
	ldr	x8, [x8, #1592]
	ldur	x9, [x29, #-8]
	cmp	x8, x9
	b.ne	.LBB4_50
// %bb.2:
	mov	w0, wzr
	.cfi_def_cfa wsp, 128
	ldp	x20, x19, [sp, #112]            // 16-byte Folded Reload
	ldp	x22, x21, [sp, #96]             // 16-byte Folded Reload
	ldp	x24, x23, [sp, #80]             // 16-byte Folded Reload
	ldp	x26, x25, [sp, #64]             // 16-byte Folded Reload
	ldp	x28, x27, [sp, #48]             // 16-byte Folded Reload
	ldp	x29, x30, [sp, #32]             // 16-byte Folded Reload
	add	sp, sp, #128
	.cfi_def_cfa_offset 0
	hint	#29
	.cfi_negate_ra_state
	.cfi_restore w19
	.cfi_restore w20
	.cfi_restore w21
	.cfi_restore w22
	.cfi_restore w23
	.cfi_restore w24
	.cfi_restore w25
	.cfi_restore w26
	.cfi_restore w27
	.cfi_restore w28
	.cfi_restore w30
	.cfi_restore w29
	ret
.LBB4_3:
	.cfi_restore_state
	adrp	x19, gate_lock
	add	x19, x19, :lo12:gate_lock
	adrp	x25, suspended
	adrp	x26, expires
	adrp	x27, dirty
	adrp	x28, maps+8
	adrp	x20, fault
	mov	w23, #1
	adrp	x22, stopping
	adrp	x21, diag_stage
	b	.LBB4_6
.LBB4_4:                                //   in Loop: Header=BB4_6 Depth=1
	strb	w23, [x20, :lo12:fault]
.LBB4_5:                                //   in Loop: Header=BB4_6 Depth=1
	mov	x0, x19
	bl	mutex_unlock
	mov	w0, #100
	bl	msleep
	bl	kthread_should_stop
	tbnz	w0, #0, .LBB4_1
.LBB4_6:                                // =>This Inner Loop Header: Depth=1
	mov	x0, x19
	bl	mutex_lock
	ldrb	w8, [x25, :lo12:suspended]
	tbnz	w8, #0, .LBB4_8
// %bb.7:                               //   in Loop: Header=BB4_6 Depth=1
	ldrb	w8, [x22, :lo12:stopping]
	tbz	w8, #0, .LBB4_13
.LBB4_8:                                //   in Loop: Header=BB4_6 Depth=1
	ldrb	w8, [x27, :lo12:dirty]
	str	xzr, [x26, :lo12:expires]
	cmp	w8, #1
	b.ne	.LBB4_5
.LBB4_9:                                //   in Loop: Header=BB4_6 Depth=1
	ldr	x0, [x28, :lo12:maps+8]
	mov	w1, #18244
	mov	w2, #7
	bl	regmap_write
	cbnz	w0, .LBB4_4
// %bb.10:                              //   in Loop: Header=BB4_6 Depth=1
	ldr	x0, [x28, :lo12:maps+8]
	sub	x2, x29, #12
	mov	w1, #18244
	stur	wzr, [x29, #-12]
	bl	regmap_read
	cbnz	w0, .LBB4_4
// %bb.11:                              //   in Loop: Header=BB4_6 Depth=1
	ldur	w8, [x29, #-12]
	cmp	w8, #7
	b.ne	.LBB4_4
// %bb.12:                              //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, active
	strb	wzr, [x27, :lo12:dirty]
	adrp	x0, .L.str
	add	x0, x0, :lo12:.L.str
	strb	wzr, [x8, :lo12:active]
	adrp	x8, empty_excursions
	ldr	w1, [x8, :lo12:empty_excursions]
	adrp	x8, empty_peak
	ldr	w2, [x8, :lo12:empty_peak]
	bl	_printk
	b	.LBB4_5
.LBB4_13:                               //   in Loop: Header=BB4_6 Depth=1
	ldrb	w8, [x20, :lo12:fault]
	cbnz	w8, .LBB4_8
// %bb.14:                              //   in Loop: Header=BB4_6 Depth=1
	ldr	x8, [x26, :lo12:expires]
	cbz	x8, .LBB4_8
// %bb.15:                              //   in Loop: Header=BB4_6 Depth=1
	mov	w0, #1
	bl	ktime_get_with_offset
	ldr	x8, [x26, :lo12:expires]
	cmp	x0, x8
	b.hs	.LBB4_8
// %bb.16:                              //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, diag_batt
	mov	w9, #-1
	sub	x2, x29, #12
	mov	w1, #18244
	stp	wzr, wzr, [sp, #12]
	str	w9, [x8, :lo12:diag_batt]
	adrp	x8, diag_primary
	str	w23, [x21, :lo12:diag_stage]
	stur	wzr, [x29, #-12]
	str	w9, [x8, :lo12:diag_primary]
	adrp	x8, diag_reason
	str	wzr, [x8, :lo12:diag_reason]
	adrp	x8, maps
	ldr	x0, [x8, :lo12:maps]
	bl	regmap_read
	ldur	w8, [x29, #-12]
	mov	w9, #-22
	cmp	w8, #7
	csel	w9, wzr, w9, eq
	cmp	w0, #0
	csel	w24, w9, w0, eq
	cbnz	w0, .LBB4_32
// %bb.17:                              //   in Loop: Header=BB4_6 Depth=1
	cmp	w8, #7
	b.ne	.LBB4_32
// %bb.18:                              //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, maps
	sub	x2, x29, #12
	mov	w1, #18246
	stur	wzr, [x29, #-12]
	ldr	x0, [x8, :lo12:maps]
	mov	w8, #2
	str	w8, [x21, :lo12:diag_stage]
	bl	regmap_read
	ldur	w8, [x29, #-12]
	mov	w9, #-22
	cmp	w8, #128
	csel	w9, wzr, w9, eq
	cmp	w0, #0
	csel	w24, w9, w0, eq
	cbnz	w0, .LBB4_32
// %bb.19:                              //   in Loop: Header=BB4_6 Depth=1
	cmp	w8, #128
	b.ne	.LBB4_32
// %bb.20:                              //   in Loop: Header=BB4_6 Depth=1
	ldr	x0, [x28, :lo12:maps+8]
	mov	w8, #3
	sub	x2, x29, #12
	mov	w1, #18246
	stur	wzr, [x29, #-12]
	str	w8, [x21, :lo12:diag_stage]
	bl	regmap_read
	ldur	w8, [x29, #-12]
	mov	w9, #-22
	cmp	w8, #128
	csel	w9, wzr, w9, eq
	cmp	w0, #0
	csel	w24, w9, w0, eq
	cbnz	w0, .LBB4_32
// %bb.21:                              //   in Loop: Header=BB4_6 Depth=1
	cmp	w8, #128
	b.ne	.LBB4_32
// %bb.22:                              //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, maps
	add	x2, sp, #16
	mov	w1, #18184
	ldr	x0, [x8, :lo12:maps]
	mov	w8, #4
	str	w8, [x21, :lo12:diag_stage]
	bl	regmap_read
	cbnz	w0, .LBB4_40
// %bb.23:                              //   in Loop: Header=BB4_6 Depth=1
	ldr	w8, [sp, #16]
	adrp	x9, diag_primary
	ldr	x0, [x28, :lo12:maps+8]
	add	x2, sp, #12
	mov	w1, #18294
	str	w8, [x9, :lo12:diag_primary]
	mov	w8, #5
	str	w8, [x21, :lo12:diag_stage]
	bl	regmap_read
	cbnz	w0, .LBB4_40
// %bb.24:                              //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, active
	mov	w10, #20
	ldp	w1, w9, [sp, #12]
	mov	w11, #8
	ldrb	w8, [x8, :lo12:active]
	cmp	w8, #0
	csel	w10, w11, w10, eq
	cmp	w1, w10
	cset	w10, hi
	tst	w9, #0x7
	cset	w9, ne
	orr	w9, w9, w10, lsl #1
	adrp	x10, diag_batt
	str	w1, [x10, :lo12:diag_batt]
	mov	w10, #6
	str	w10, [x21, :lo12:diag_stage]
	adrp	x10, diag_reason
	str	w9, [x10, :lo12:diag_reason]
	cbnz	w9, .LBB4_31
// %bb.25:                              //   in Loop: Header=BB4_6 Depth=1
	cbz	w8, .LBB4_30
// %bb.26:                              //   in Loop: Header=BB4_6 Depth=1
	cmp	w1, #9
	b.lo	.LBB4_30
// %bb.27:                              //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, empty_excursions
	ldr	w8, [x8, :lo12:empty_excursions]
	cbz	w8, .LBB4_49
.LBB4_28:                               //   in Loop: Header=BB4_6 Depth=1
	adrp	x9, empty_peak
	add	w8, w8, #1
	ldr	w9, [x9, :lo12:empty_peak]
	cmp	w1, w9
	adrp	x9, empty_excursions
	str	w8, [x9, :lo12:empty_excursions]
	b.ls	.LBB4_30
// %bb.29:                              //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, empty_peak
	str	w1, [x8, :lo12:empty_peak]
.LBB4_30:                               //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, diag_reason
	ldr	w8, [x8, :lo12:diag_reason]
	cbz	w8, .LBB4_33
.LBB4_31:                               //   in Loop: Header=BB4_6 Depth=1
	mov	w24, #-125
	b	.LBB4_41
.LBB4_32:                               //   in Loop: Header=BB4_6 Depth=1
	cbnz	w24, .LBB4_41
.LBB4_33:                               //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, active
	ldr	x0, [x28, :lo12:maps+8]
	ldrb	w8, [x8, :lo12:active]
	cbz	w8, .LBB4_35
// %bb.34:                              //   in Loop: Header=BB4_6 Depth=1
	sub	x2, x29, #12
	mov	w1, #18244
	stur	wzr, [x29, #-12]
	bl	regmap_read
	ldur	w8, [x29, #-12]
	orr	w8, w0, w8
	cbz	w8, .LBB4_5
	b	.LBB4_39
.LBB4_35:                               //   in Loop: Header=BB4_6 Depth=1
	sub	x2, x29, #12
	mov	w1, #18244
	stur	wzr, [x29, #-12]
	bl	regmap_read
	cbnz	w0, .LBB4_39
// %bb.36:                              //   in Loop: Header=BB4_6 Depth=1
	ldur	w8, [x29, #-12]
	cmp	w8, #7
	b.ne	.LBB4_39
// %bb.37:                              //   in Loop: Header=BB4_6 Depth=1
	ldr	x0, [x28, :lo12:maps+8]
	mov	w1, #18244
	mov	w2, wzr
	strb	w23, [x27, :lo12:dirty]
	bl	regmap_write
	cbnz	w0, .LBB4_39
// %bb.38:                              //   in Loop: Header=BB4_6 Depth=1
	ldr	x0, [x28, :lo12:maps+8]
	sub	x2, x29, #12
	mov	w1, #18244
	stur	wzr, [x29, #-12]
	bl	regmap_read
	ldur	w8, [x29, #-12]
	orr	w8, w0, w8
	cbz	w8, .LBB4_48
.LBB4_39:                               //   in Loop: Header=BB4_6 Depth=1
	str	xzr, [x26, :lo12:expires]
	strb	w23, [x20, :lo12:fault]
	ldrb	w8, [x27, :lo12:dirty]
	cmp	w8, #1
	b.ne	.LBB4_5
	b	.LBB4_9
.LBB4_40:                               //   in Loop: Header=BB4_6 Depth=1
	mov	w24, w0
.LBB4_41:                               //   in Loop: Header=BB4_6 Depth=1
	str	xzr, [x26, :lo12:expires]
	strb	w23, [x20, :lo12:fault]
	ldrb	w8, [x27, :lo12:dirty]
	cmp	w8, #1
	b.ne	.LBB4_47
// %bb.42:                              //   in Loop: Header=BB4_6 Depth=1
	ldr	x0, [x28, :lo12:maps+8]
	mov	w1, #18244
	mov	w2, #7
	bl	regmap_write
	cbnz	w0, .LBB4_46
// %bb.43:                              //   in Loop: Header=BB4_6 Depth=1
	ldr	x0, [x28, :lo12:maps+8]
	sub	x2, x29, #12
	mov	w1, #18244
	stur	wzr, [x29, #-12]
	bl	regmap_read
	cbnz	w0, .LBB4_46
// %bb.44:                              //   in Loop: Header=BB4_6 Depth=1
	ldur	w8, [x29, #-12]
	cmp	w8, #7
	b.ne	.LBB4_46
// %bb.45:                              //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, active
	strb	wzr, [x27, :lo12:dirty]
	adrp	x0, .L.str
	add	x0, x0, :lo12:.L.str
	strb	wzr, [x8, :lo12:active]
	adrp	x8, empty_excursions
	ldr	w1, [x8, :lo12:empty_excursions]
	adrp	x8, empty_peak
	ldr	w2, [x8, :lo12:empty_peak]
	bl	_printk
	b	.LBB4_47
.LBB4_46:                               //   in Loop: Header=BB4_6 Depth=1
	strb	w23, [x20, :lo12:fault]
.LBB4_47:                               //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, diag_reason
	ldr	w2, [x21, :lo12:diag_stage]
	adrp	x0, .L.str.5
	add	x0, x0, :lo12:.L.str.5
	mov	w1, w24
	ldr	w3, [x8, :lo12:diag_reason]
	adrp	x8, diag_primary
	ldr	w4, [x8, :lo12:diag_primary]
	adrp	x8, diag_batt
	ldr	w5, [x8, :lo12:diag_batt]
	bl	_printk
	b	.LBB4_5
.LBB4_48:                               //   in Loop: Header=BB4_6 Depth=1
	adrp	x8, active
	adrp	x0, .L.str.6
	add	x0, x0, :lo12:.L.str.6
	strb	w23, [x8, :lo12:active]
	bl	_printk
	b	.LBB4_5
.LBB4_49:                               //   in Loop: Header=BB4_6 Depth=1
	adrp	x0, .L.str.7
	add	x0, x0, :lo12:.L.str.7
	bl	_printk
	adrp	x8, empty_excursions
	ldr	w1, [sp, #12]
	ldr	w8, [x8, :lo12:empty_excursions]
	b	.LBB4_28
.LBB4_50:
	bl	__stack_chk_fail
.Lfunc_end4:
	.size	thread, .Lfunc_end4-thread
	.cfi_endproc
                                        // -- End function
	.p2align	2                               // -- Begin function pm_event
	.type	pm_event,@function
	.word	709684260                       // @pm_event
                                        // 0x2a4cec24
pm_event:
	.cfi_startproc
// %bb.0:
	hint	#25
	.cfi_negate_ra_state
	sub	sp, sp, #48
	.cfi_def_cfa_offset 48
	stp	x29, x30, [sp, #16]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #32]             // 16-byte Folded Spill
	add	x29, sp, #16
	.cfi_def_cfa w29, 32
	.cfi_offset w19, -8
	.cfi_offset w20, -16
	.cfi_offset w30, -24
	.cfi_offset w29, -32
	.cfi_remember_state
	mrs	x8, SP_EL0
	adrp	x0, gate_lock
	add	x0, x0, :lo12:gate_lock
	ldr	x8, [x8, #1592]
	mov	x20, x1
	str	x8, [sp, #8]
	bl	mutex_lock
	mov	w19, #1
	cmp	x20, #6
	b.hi	.LBB5_9
// %bb.1:
	mov	w8, #1
	mov	w10, #42
	lsl	x9, x8, x20
	tst	x9, x10
	b.ne	.LBB5_4
// %bb.2:
	mov	w8, #1
	mov	w9, #84
	lsl	x8, x8, x20
	tst	x8, x9
	b.eq	.LBB5_9
// %bb.3:
	adrp	x8, suspended
	adrp	x9, expires
	strb	wzr, [x8, :lo12:suspended]
	str	xzr, [x9, :lo12:expires]
	b	.LBB5_9
.LBB5_4:
	adrp	x20, dirty
	adrp	x9, suspended
	adrp	x11, expires
	ldrb	w10, [x20, :lo12:dirty]
	strb	w8, [x9, :lo12:suspended]
	str	xzr, [x11, :lo12:expires]
	cmp	w10, #1
	b.ne	.LBB5_9
// %bb.5:
	adrp	x19, maps+8
	mov	w1, #18244
	mov	w2, #7
	ldr	x0, [x19, :lo12:maps+8]
	bl	regmap_write
	cbnz	w0, .LBB5_8
// %bb.6:
	ldr	x0, [x19, :lo12:maps+8]
	add	x2, sp, #4
	mov	w1, #18244
	str	wzr, [sp, #4]
	bl	regmap_read
	cbnz	w0, .LBB5_8
// %bb.7:
	ldr	w8, [sp, #4]
	cmp	w8, #7
	b.eq	.LBB5_11
.LBB5_8:
	adrp	x8, fault
	mov	w9, #1
	mov	w19, #32770
	strb	w9, [x8, :lo12:fault]
.LBB5_9:
	adrp	x0, gate_lock
	add	x0, x0, :lo12:gate_lock
	bl	mutex_unlock
	mrs	x8, SP_EL0
	ldr	x8, [x8, #1592]
	ldr	x9, [sp, #8]
	cmp	x8, x9
	b.ne	.LBB5_12
// %bb.10:
	mov	w0, w19
	.cfi_def_cfa wsp, 48
	ldp	x20, x19, [sp, #32]             // 16-byte Folded Reload
	ldp	x29, x30, [sp, #16]             // 16-byte Folded Reload
	add	sp, sp, #48
	.cfi_def_cfa_offset 0
	hint	#29
	.cfi_negate_ra_state
	.cfi_restore w19
	.cfi_restore w20
	.cfi_restore w30
	.cfi_restore w29
	ret
.LBB5_11:
	.cfi_restore_state
	adrp	x8, active
	adrp	x9, empty_excursions
	adrp	x10, empty_peak
	strb	wzr, [x20, :lo12:dirty]
	adrp	x0, .L.str
	add	x0, x0, :lo12:.L.str
	strb	wzr, [x8, :lo12:active]
	ldr	w1, [x9, :lo12:empty_excursions]
	ldr	w2, [x10, :lo12:empty_peak]
	bl	_printk
	mov	w19, #1
	b	.LBB5_9
.LBB5_12:
	bl	__stack_chk_fail
.Lfunc_end5:
	.size	pm_event, .Lfunc_end5-pm_event
	.cfi_endproc
                                        // -- End function
	.p2align	2                               // -- Begin function reboot_event
	.type	reboot_event,@function
	.word	709684260                       // @reboot_event
                                        // 0x2a4cec24
reboot_event:
	.cfi_startproc
// %bb.0:
	hint	#25
	.cfi_negate_ra_state
	sub	sp, sp, #64
	.cfi_def_cfa_offset 64
	stp	x29, x30, [sp, #16]             // 16-byte Folded Spill
	stp	x22, x21, [sp, #32]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #48]             // 16-byte Folded Spill
	add	x29, sp, #16
	.cfi_def_cfa w29, 48
	.cfi_offset w19, -8
	.cfi_offset w20, -16
	.cfi_offset w21, -24
	.cfi_offset w22, -32
	.cfi_offset w30, -40
	.cfi_offset w29, -48
	.cfi_remember_state
	mrs	x8, SP_EL0
	adrp	x0, gate_lock
	add	x0, x0, :lo12:gate_lock
	ldr	x8, [x8, #1592]
	str	x8, [sp, #8]
	bl	mutex_lock
	adrp	x19, dirty
	adrp	x8, stopping
	mov	w20, #1
	adrp	x10, expires
	ldrb	w9, [x19, :lo12:dirty]
	strb	w20, [x8, :lo12:stopping]
	str	xzr, [x10, :lo12:expires]
	cmp	w9, #1
	b.ne	.LBB6_7
// %bb.1:
	adrp	x21, maps+8
	adrp	x22, fault
	b	.LBB6_3
.LBB6_2:                                //   in Loop: Header=BB6_3 Depth=1
	mov	w0, #100
	strb	w20, [x22, :lo12:fault]
	bl	msleep
	ldrb	w8, [x19, :lo12:dirty]
	tbz	w8, #0, .LBB6_7
.LBB6_3:                                // =>This Inner Loop Header: Depth=1
	ldr	x0, [x21, :lo12:maps+8]
	mov	w1, #18244
	mov	w2, #7
	bl	regmap_write
	cbnz	w0, .LBB6_2
// %bb.4:                               //   in Loop: Header=BB6_3 Depth=1
	ldr	x0, [x21, :lo12:maps+8]
	add	x2, sp, #4
	mov	w1, #18244
	str	wzr, [sp, #4]
	bl	regmap_read
	cbnz	w0, .LBB6_2
// %bb.5:                               //   in Loop: Header=BB6_3 Depth=1
	ldr	w8, [sp, #4]
	cmp	w8, #7
	b.ne	.LBB6_2
// %bb.6:
	adrp	x8, active
	adrp	x9, empty_excursions
	adrp	x10, empty_peak
	strb	wzr, [x19, :lo12:dirty]
	adrp	x0, .L.str
	add	x0, x0, :lo12:.L.str
	strb	wzr, [x8, :lo12:active]
	ldr	w1, [x9, :lo12:empty_excursions]
	ldr	w2, [x10, :lo12:empty_peak]
	bl	_printk
.LBB6_7:
	adrp	x0, gate_lock
	add	x0, x0, :lo12:gate_lock
	bl	mutex_unlock
	mrs	x8, SP_EL0
	ldr	x8, [x8, #1592]
	ldr	x9, [sp, #8]
	cmp	x8, x9
	b.ne	.LBB6_9
// %bb.8:
	mov	w0, #1
	.cfi_def_cfa wsp, 64
	ldp	x20, x19, [sp, #48]             // 16-byte Folded Reload
	ldp	x22, x21, [sp, #32]             // 16-byte Folded Reload
	ldp	x29, x30, [sp, #16]             // 16-byte Folded Reload
	add	sp, sp, #64
	.cfi_def_cfa_offset 0
	hint	#29
	.cfi_negate_ra_state
	.cfi_restore w19
	.cfi_restore w20
	.cfi_restore w21
	.cfi_restore w22
	.cfi_restore w30
	.cfi_restore w29
	ret
.LBB6_9:
	.cfi_restore_state
	bl	__stack_chk_fail
.Lfunc_end6:
	.size	reboot_event, .Lfunc_end6-reboot_event
	.cfi_endproc
                                        // -- End function
	.type	__param_str_active,@object      // @__param_str_active
	.section	.rodata,"a",@progbits
__param_str_active:
	.asciz	"active"
	.size	__param_str_active, 7

	.type	active,@object                  // @active
	.local	active
	.comm	active,1,4
	.type	__param_active,@object          // @__param_active
	.section	__param,"a",@progbits
	.p2align	3, 0x0
__param_active:
	.xword	__param_str_active
	.xword	__this_module
	.xword	param_ops_bool
	.hword	256                             // 0x100
	.byte	255                             // 0xff
	.byte	0                               // 0x0
	.zero	4
	.xword	active
	.size	__param_active, 40

	.type	__UNIQUE_ID_activetype457,@object // @__UNIQUE_ID_activetype457
	.section	.modinfo,"a",@progbits
__UNIQUE_ID_activetype457:
	.asciz	"parmtype=active:bool"
	.size	__UNIQUE_ID_activetype457, 21

	.type	__param_str_fault,@object       // @__param_str_fault
	.section	.rodata,"a",@progbits
__param_str_fault:
	.asciz	"fault"
	.size	__param_str_fault, 6

	.type	fault,@object                   // @fault
	.local	fault
	.comm	fault,1,4
	.type	__param_fault,@object           // @__param_fault
	.section	__param,"a",@progbits
	.p2align	3, 0x0
__param_fault:
	.xword	__param_str_fault
	.xword	__this_module
	.xword	param_ops_bool
	.hword	256                             // 0x100
	.byte	255                             // 0xff
	.byte	0                               // 0x0
	.zero	4
	.xword	fault
	.size	__param_fault, 40

	.type	__UNIQUE_ID_faulttype458,@object // @__UNIQUE_ID_faulttype458
	.section	.modinfo,"a",@progbits
__UNIQUE_ID_faulttype458:
	.asciz	"parmtype=fault:bool"
	.size	__UNIQUE_ID_faulttype458, 20

	.type	__param_str_lease,@object       // @__param_str_lease
	.section	.rodata,"a",@progbits
__param_str_lease:
	.asciz	"lease"
	.size	__param_str_lease, 6

	.type	lease_ops,@object               // @lease_ops
	.p2align	3, 0x0
lease_ops:
	.word	0                               // 0x0
	.zero	4
	.xword	lease_set
	.xword	0
	.xword	0
	.size	lease_ops, 32

	.type	__param_lease,@object           // @__param_lease
	.section	__param,"a",@progbits
	.p2align	3, 0x0
__param_lease:
	.xword	__param_str_lease
	.xword	__this_module
	.xword	lease_ops
	.hword	128                             // 0x80
	.byte	255                             // 0xff
	.byte	0                               // 0x0
	.zero	4
	.zero	8
	.size	__param_lease, 40

	.type	__UNIQUE_ID___addressable_init_module466,@object // @__UNIQUE_ID___addressable_init_module466
	.section	.init.data,"aw",@progbits
	.p2align	3
__UNIQUE_ID___addressable_init_module466:
	.xword	init_module
	.size	__UNIQUE_ID___addressable_init_module466, 8

	.type	__UNIQUE_ID___addressable_cleanup_module467,@object // @__UNIQUE_ID___addressable_cleanup_module467
	.section	.exit.data,"aw",@progbits
	.p2align	3
__UNIQUE_ID___addressable_cleanup_module467:
	.xword	cleanup_module
	.size	__UNIQUE_ID___addressable_cleanup_module467, 8

	.type	__UNIQUE_ID_license468,@object  // @__UNIQUE_ID_license468
	.section	.modinfo,"a",@progbits
__UNIQUE_ID_license468:
	.asciz	"license=GPL"
	.size	__UNIQUE_ID_license468, 12

	.type	__UNIQUE_ID_description469,@object // @__UNIQUE_ID_description469
__UNIQUE_ID_description469:
	.asciz	"description=Leased Trust USB Power, PM8550B empty-battery VCMP only"
	.size	__UNIQUE_ID_description469, 68

	.type	gate_lock,@object               // @gate_lock
	.data
	.p2align	3, 0x0
gate_lock:
	.zero	8
	.zero	4
	.zero	4
	.xword	gate_lock+16
	.xword	gate_lock+16
	.zero	16
	.size	gate_lock, 48

	.type	ready,@object                   // @ready
	.local	ready
	.comm	ready,1,1
	.type	stopping,@object                // @stopping
	.local	stopping
	.comm	stopping,1,1
	.type	expires,@object                 // @expires
	.local	expires
	.comm	expires,8,8
	.type	suspended,@object               // @suspended
	.local	suspended
	.comm	suspended,1,1
	.type	dirty,@object                   // @dirty
	.local	dirty
	.comm	dirty,1,1
	.type	maps,@object                    // @maps
	.local	maps
	.comm	maps,16,8
	.type	.L.str,@object                  // @.str
	.section	.rodata.str1.1,"aMS",@progbits,1
.L.str:
	.asciz	"\0016x6_trust_usb restored battery VCMP=07 empty_excursions=%u empty_peak=%u\n"
	.size	.L.str, 75

	.type	empty_excursions,@object        // @empty_excursions
	.local	empty_excursions
	.comm	empty_excursions,4,4
	.type	empty_peak,@object              // @empty_peak
	.local	empty_peak
	.comm	empty_peak,4,4
	.type	.L.str.1,@object                // @.str.1
.L.str.1:
	.asciz	"/soc/qcom,spmi@c42d000/qcom,pm8550b@7"
	.size	.L.str.1, 38

	.type	.L.str.2,@object                // @.str.2
.L.str.2:
	.asciz	"/soc/qcom,spmi@c42d000/qcom,pm8550@1"
	.size	.L.str.2, 37

	.type	devices,@object                 // @devices
	.local	devices
	.comm	devices,16,8
	.type	pm_nb,@object                   // @pm_nb
	.data
	.p2align	3, 0x0
pm_nb:
	.xword	pm_event
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.size	pm_nb, 24

	.type	reboot_nb,@object               // @reboot_nb
	.p2align	3, 0x0
reboot_nb:
	.xword	reboot_event
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.size	reboot_nb, 24

	.type	.L.str.3,@object                // @.str.3
	.section	.rodata.str1.1,"aMS",@progbits,1
.L.str.3:
	.asciz	"x6-usb-power"
	.size	.L.str.3, 13

	.type	worker,@object                  // @worker
	.local	worker
	.comm	worker,8,8
	.type	.L.str.4,@object                // @.str.4
.L.str.4:
	.asciz	"\0016x6_trust_usb ready; default off; 1500ms renewable lease\n"
	.size	.L.str.4, 59

	.type	.L.str.5,@object                // @.str.5
.L.str.5:
	.asciz	"\0014x6_trust_usb guard blocked %d diag_v1 stage=%u reason_mask=%u primary_4708=0x%x battery_4776=0x%x\n"
	.size	.L.str.5, 101

	.type	diag_stage,@object              // @diag_stage
	.local	diag_stage
	.comm	diag_stage,4,4
	.type	diag_reason,@object             // @diag_reason
	.local	diag_reason
	.comm	diag_reason,4,4
	.type	diag_primary,@object            // @diag_primary
	.local	diag_primary
	.comm	diag_primary,4,4
	.type	diag_batt,@object               // @diag_batt
	.local	diag_batt
	.comm	diag_batt,4,4
	.type	.L.str.6,@object                // @.str.6
.L.str.6:
	.asciz	"\0016x6_trust_usb active battery VCMP only\n"
	.size	.L.str.6, 41

	.type	.L.str.7,@object                // @.str.7
.L.str.7:
	.asciz	"\0016x6_trust_usb empty excursion accepted adc=%u active_limit=20 entry_limit=8\n"
	.size	.L.str.7, 78

	.section	".note.GNU-stack","",@progbits
	.addrsig
	.addrsig_sym init_module
	.addrsig_sym cleanup_module
	.addrsig_sym lease_set
	.addrsig_sym thread
	.addrsig_sym pm_event
	.addrsig_sym reboot_event
	.addrsig_sym __param_str_active
	.addrsig_sym __this_module
	.addrsig_sym param_ops_bool
	.addrsig_sym active
	.addrsig_sym __param_active
	.addrsig_sym __UNIQUE_ID_activetype457
	.addrsig_sym __param_str_fault
	.addrsig_sym fault
	.addrsig_sym __param_fault
	.addrsig_sym __UNIQUE_ID_faulttype458
	.addrsig_sym __param_str_lease
	.addrsig_sym lease_ops
	.addrsig_sym __param_lease
	.addrsig_sym __UNIQUE_ID___addressable_init_module466
	.addrsig_sym __UNIQUE_ID___addressable_cleanup_module467
	.addrsig_sym __UNIQUE_ID_license468
	.addrsig_sym __UNIQUE_ID_description469
	.addrsig_sym gate_lock
	.addrsig_sym pm_nb
	.addrsig_sym reboot_nb
