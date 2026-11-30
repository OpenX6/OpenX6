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
	stp	x29, x30, [sp, #-96]!           // 16-byte Folded Spill
	.cfi_def_cfa_offset 96
	stp	x28, x27, [sp, #16]             // 16-byte Folded Spill
	stp	x26, x25, [sp, #32]             // 16-byte Folded Spill
	stp	x24, x23, [sp, #48]             // 16-byte Folded Spill
	stp	x22, x21, [sp, #64]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #80]             // 16-byte Folded Spill
	mov	x29, sp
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
	mov	x23, xzr
	mov	x24, xzr
	mov	x25, #-28
	adrp	x22, core
	add	x22, x22, :lo12:core
	adrp	x26, registered
	mov	w27, #144
	adrp	x21, sites
	add	x21, x21, :lo12:sites
.LBB0_1:                                // =>This Inner Loop Header: Depth=1
	add	x8, x25, #28
	cmp	x8, #2
	b.hi	.LBB0_4
// %bb.2:                               //   in Loop: Header=BB0_1 Depth=1
	cmp	x23, #23
	b.hi	.LBB0_21
// %bb.3:                               //   in Loop: Header=BB0_1 Depth=1
	ldr	x19, [x22, x23]
	adrp	x8, core_op
	add	x8, x8, :lo12:core_op
	mov	w10, #12
	add	x8, x8, x24
	mov	x9, x24
	b	.LBB0_5
.LBB0_4:                                //   in Loop: Header=BB0_1 Depth=1
	add	w8, w25, #25
	mov	w10, #3600
	umull	x9, w8, w27
	umaddl	x19, w8, w27, x21
	add	x9, x9, #140
	add	x8, x19, #140
.LBB0_5:                                //   in Loop: Header=BB0_1 Depth=1
	subs	x9, x10, x9
	b.lo	.LBB0_21
// %bb.6:                               //   in Loop: Header=BB0_1 Depth=1
	cmp	x9, #4
	b.lo	.LBB0_21
// %bb.7:                               //   in Loop: Header=BB0_1 Depth=1
	mov	x0, x19
	ldr	w28, [x8]
	bl	register_kprobe
	cbnz	w0, .LBB0_17
// %bb.8:                               //   in Loop: Header=BB0_1 Depth=1
	ldr	w8, [x26, :lo12:registered]
	ldr	w9, [x19, #80]
	add	w8, w8, #1
	cmp	w9, w28
	str	w8, [x26, :lo12:registered]
	b.ne	.LBB0_18
// %bb.9:                               //   in Loop: Header=BB0_1 Depth=1
	add	x24, x24, #4
	add	x23, x23, #8
	adds	x25, x25, #1
	b.lo	.LBB0_1
// %bb.10:
	mov	x19, xzr
.LBB0_11:                               // =>This Inner Loop Header: Depth=1
	ldr	x0, [x22, x19]
	bl	enable_kprobe
	cbnz	w0, .LBB0_17
// %bb.12:                              //   in Loop: Header=BB0_11 Depth=1
	add	x19, x19, #8
	cmp	x19, #24
	b.ne	.LBB0_11
// %bb.13:
	mov	w0, #2100
	bl	msleep
	mov	x19, xzr
.LBB0_14:                               // =>This Inner Loop Header: Depth=1
	add	x0, x21, x19
	bl	enable_kprobe
	cbnz	w0, .LBB0_17
// %bb.15:                              //   in Loop: Header=BB0_14 Depth=1
	add	x19, x19, #144
	cmp	x19, #3600
	b.ne	.LBB0_14
// %bb.16:
	adrp	x8, ready
	mov	w9, #1
	adrp	x0, .L.str.28
	add	x0, x0, :lo12:.L.str.28
	strb	w9, [x8, :lo12:ready]
	bl	_printk
	mov	w20, wzr
	b	.LBB0_20
.LBB0_17:
	mov	w20, w0
	b	.LBB0_19
.LBB0_18:
	mov	w20, #-116
.LBB0_19:
	bl	remove_all
	adrp	x0, .L.str.29
	add	x0, x0, :lo12:.L.str.29
	mov	w1, w20
	bl	_printk
.LBB0_20:
	mov	w0, w20
	.cfi_def_cfa wsp, 96
	ldp	x20, x19, [sp, #80]             // 16-byte Folded Reload
	ldp	x22, x21, [sp, #64]             // 16-byte Folded Reload
	ldp	x24, x23, [sp, #48]             // 16-byte Folded Reload
	ldp	x26, x25, [sp, #32]             // 16-byte Folded Reload
	ldp	x28, x27, [sp, #16]             // 16-byte Folded Reload
	ldp	x29, x30, [sp], #96             // 16-byte Folded Reload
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
.LBB0_21:
	.cfi_restore_state
	brk	#0x1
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
	stp	x29, x30, [sp, #-16]!           // 16-byte Folded Spill
	.cfi_def_cfa_offset 16
	mov	x29, sp
	.cfi_def_cfa w29, 16
	.cfi_offset w30, -8
	.cfi_offset w29, -16
	bl	remove_all
	adrp	x0, .L.str.30
	add	x0, x0, :lo12:.L.str.30
	bl	_printk
	.cfi_def_cfa wsp, 16
	ldp	x29, x30, [sp], #16             // 16-byte Folded Reload
	.cfi_def_cfa_offset 0
	hint	#29
	.cfi_negate_ra_state
	.cfi_restore w30
	.cfi_restore w29
	ret
.Lfunc_end1:
	.size	cleanup_module, .Lfunc_end1-cleanup_module
	.cfi_endproc
                                        // -- End function
	.text
	.p2align	2                               // -- Begin function get_counter
	.type	get_counter,@function
	.word	3326885372                      // @get_counter
                                        // 0xc64c3dfc
get_counter:
	.cfi_startproc
// %bb.0:
	hint	#25
	.cfi_negate_ra_state
	stp	x29, x30, [sp, #-16]!           // 16-byte Folded Spill
	.cfi_def_cfa_offset 16
	mov	x29, sp
	.cfi_def_cfa w29, 16
	.cfi_offset w30, -8
	.cfi_offset w29, -16
	ldr	x8, [x1, #32]
	adrp	x2, .L.str
	add	x2, x2, :lo12:.L.str
	mov	w1, #4096
	ldr	x3, [x8]
	bl	scnprintf
	.cfi_def_cfa wsp, 16
	ldp	x29, x30, [sp], #16             // 16-byte Folded Reload
	.cfi_def_cfa_offset 0
	hint	#29
	.cfi_negate_ra_state
	.cfi_restore w30
	.cfi_restore w29
	ret
.Lfunc_end2:
	.size	get_counter, .Lfunc_end2-get_counter
	.cfi_endproc
                                        // -- End function
	.p2align	2                               // -- Begin function get_missed
	.type	get_missed,@function
	.word	3326885372                      // @get_missed
                                        // 0xc64c3dfc
get_missed:
	.cfi_startproc
// %bb.0:
	hint	#25
	.cfi_negate_ra_state
	stp	x29, x30, [sp, #-16]!           // 16-byte Folded Spill
	.cfi_def_cfa_offset 16
	mov	x29, sp
	.cfi_def_cfa w29, 16
	.cfi_offset w30, -8
	.cfi_offset w29, -16
	adrp	x8, capture+32
	adrp	x9, snapshot+32
	adrp	x10, offline+32
	adrp	x11, sites+32
	add	x11, x11, :lo12:sites+32
	adrp	x2, .L.str.1
	add	x2, x2, :lo12:.L.str.1
	ldr	x8, [x8, :lo12:capture+32]
	ldr	x9, [x9, :lo12:snapshot+32]
	mov	w1, #4096
	ldr	x10, [x10, :lo12:offline+32]
	ldr	x12, [x11]
	ldr	x13, [x11, #144]
	add	x8, x9, x8
	ldr	x14, [x11, #288]
	ldr	x15, [x11, #432]
	add	x10, x12, x10
	ldr	x16, [x11, #576]
	add	x8, x10, x8
	ldr	x9, [x11, #720]
	add	x13, x14, x13
	ldr	x10, [x11, #1008]
	add	x13, x15, x13
	ldr	x14, [x11, #1152]
	add	x13, x16, x13
	ldr	x12, [x11, #864]
	add	x9, x9, x13
	ldr	x15, [x11, #1296]
	ldr	x16, [x11, #1440]
	add	x10, x14, x10
	ldr	x13, [x11, #1584]
	add	x9, x12, x9
	ldr	x12, [x11, #1728]
	add	x10, x15, x10
	ldr	x14, [x11, #2016]
	add	x8, x9, x8
	ldr	x15, [x11, #2160]
	add	x10, x16, x10
	ldr	x9, [x11, #1872]
	add	x10, x13, x10
	ldr	x16, [x11, #2304]
	add	x10, x12, x10
	ldr	x13, [x11, #2448]
	add	x14, x15, x14
	ldr	x12, [x11, #2592]
	add	x9, x9, x10
	ldr	x10, [x11, #2736]
	add	x14, x16, x14
	ldr	x15, [x11, #2880]
	add	x13, x13, x14
	ldr	x16, [x11, #3024]
	add	x12, x12, x13
	ldr	x14, [x11, #3168]
	add	x10, x10, x12
	ldr	x13, [x11, #3312]
	add	x8, x9, x8
	ldr	x11, [x11, #3456]
	add	x9, x15, x10
	add	x9, x16, x9
	add	x10, x13, x14
	add	x8, x9, x8
	add	x9, x11, x10
	add	x3, x9, x8
	bl	scnprintf
	.cfi_def_cfa wsp, 16
	ldp	x29, x30, [sp], #16             // 16-byte Folded Reload
	.cfi_def_cfa_offset 0
	hint	#29
	.cfi_negate_ra_state
	.cfi_restore w30
	.cfi_restore w29
	ret
.Lfunc_end3:
	.size	get_missed, .Lfunc_end3-get_missed
	.cfi_endproc
                                        // -- End function
	.p2align	2                               // -- Begin function capture_request
	.type	capture_request,@function
	.word	2797493721                      // @capture_request
                                        // 0xa6be5dd9
capture_request:
	.cfi_startproc
// %bb.0:
	ldp	x8, x9, [x1, #168]
	cmp	x9, #20
	and	x9, x8, #0x3
	ccmp	x9, #0, #0, eq
	b.eq	.LBB4_2
.LBB4_1:
	mov	w0, wzr
	str	xzr, [x1, #176]
	ret
.LBB4_2:
	ldr	x9, [x1, #248]
	add	x10, x9, #64
	cmp	x10, x8
	b.hi	.LBB4_1
// %bb.3:
	add	x9, x9, #1024
	cmp	x9, x8
	b.lo	.LBB4_1
// %bb.4:
	//APP
	mrs	x9, SP_EL0
	//NO_APP
	ldr	x9, [x9, #56]
	cmp	x8, x9
	b.lo	.LBB4_1
// %bb.5:
	add	x9, x9, #4, lsl #12             // =16384
	add	x10, x8, #20
	cmp	x10, x9
	b.hi	.LBB4_1
// %bb.6:
	ldr	w9, [x8, #8]
	cmp	w9, #515
	b.ne	.LBB4_1
// %bb.7:
	str	x8, [x1, #176]
	//APP
.Ltmp0:
	b	.LBB4_9
.Ltmp1:
	.section	.altinstructions,"a",@progbits
.Ltmp2:
	.word	.Ltmp0-.Ltmp2
.Ltmp3:
	.word	alt_cb_patch_nops-.Ltmp3
	.hword	32794
	.byte	.Ltmp1-.Ltmp0
	.byte	.Ltmp4-.Ltmp5
	.text

.Ltmp5:
.Ltmp4:

	//NO_APP
// %bb.8:
	mov	w8, #1
	adrp	x9, captured
	add	x9, x9, :lo12:captured
	//APP
	stadd	x8, [x9]

	//NO_APP
	mov	w0, wzr
	ret
.LBB4_9:                                // Block address taken
                                        // Label of block must be emitted
	adrp	x8, captured
	add	x8, x8, :lo12:captured
	//APP
	// atomic64_add
	prfm	pstl1strm, [x8]
.Ltmp6:
	ldxr	x9, [x8]
	add	x9, x9, #1
	stxr	w10, x9, [x8]
	cbnz	w10, .Ltmp6
	//NO_APP
	mov	w0, wzr
	ret
.Lfunc_end4:
	.size	capture_request, .Lfunc_end4-capture_request
	.cfi_endproc
                                        // -- End function
	.p2align	2                               // -- Begin function copy_locked
	.type	copy_locked,@function
	.word	2797493721                      // @copy_locked
                                        // 0xa6be5dd9
copy_locked:
	.cfi_startproc
// %bb.0:
	ldr	x8, [x1, #176]
	cbz	x8, .LBB5_2
// %bb.1:
	tst	x8, #0x3
	b.eq	.LBB5_3
.LBB5_2:
	mov	w0, wzr
	ret
.LBB5_3:
	ldr	x9, [x1, #248]
	add	x10, x9, #64
	cmp	x10, x8
	b.hi	.LBB5_2
// %bb.4:
	add	x9, x9, #1024
	cmp	x9, x8
	b.lo	.LBB5_2
// %bb.5:
	//APP
	mrs	x9, SP_EL0
	//NO_APP
	ldr	x9, [x9, #56]
	cmp	x8, x9
	b.lo	.LBB5_2
// %bb.6:
	add	x9, x9, #4, lsl #12             // =16384
	add	x10, x8, #20
	cmp	x10, x9
	b.hi	.LBB5_2
// %bb.7:
	ldr	w9, [x8, #8]
	cmp	w9, #515
	b.ne	.LBB5_2
// %bb.8:
	ldr	w9, [x1, #168]
	cbnz	w9, .LBB5_2
// %bb.9:
	ldr	x9, [x1, #160]
	ldr	w9, [x9, #772]
	str	w9, [x8, #16]
	//APP
.Ltmp7:
	b	.LBB5_11
.Ltmp8:
	.section	.altinstructions,"a",@progbits
.Ltmp9:
	.word	.Ltmp7-.Ltmp9
.Ltmp10:
	.word	alt_cb_patch_nops-.Ltmp10
	.hword	32794
	.byte	.Ltmp8-.Ltmp7
	.byte	.Ltmp11-.Ltmp12
	.text

.Ltmp12:
.Ltmp11:

	//NO_APP
// %bb.10:
	mov	w8, #1
	adrp	x9, copied
	add	x9, x9, :lo12:copied
	//APP
	stadd	x8, [x9]

	//NO_APP
	mov	w0, wzr
	ret
.LBB5_11:                               // Block address taken
                                        // Label of block must be emitted
	adrp	x8, copied
	add	x8, x8, :lo12:copied
	//APP
	// atomic64_add
	prfm	pstl1strm, [x8]
.Ltmp13:
	ldxr	x9, [x8]
	add	x9, x9, #1
	stxr	w10, x9, [x8]
	cbnz	w10, .Ltmp13
	//NO_APP
	mov	w0, wzr
	ret
.Lfunc_end5:
	.size	copy_locked, .Lfunc_end5-copy_locked
	.cfi_endproc
                                        // -- End function
	.p2align	2                               // -- Begin function disconnected
	.type	disconnected,@function
	.word	2797493721                      // @disconnected
                                        // 0xa6be5dd9
disconnected:
	.cfi_startproc
// %bb.0:
	ldr	x8, [x1, #176]
	cmp	x8, #20
	b.ne	.LBB6_2
// %bb.1:
	ldr	x8, [x1, #168]
	tst	x8, #0x3
	b.eq	.LBB6_3
.LBB6_2:
	mov	w0, wzr
	ret
.LBB6_3:
	ldr	x9, [x1, #248]
	mov	w0, wzr
	add	x10, x9, #64
	cmp	x10, x8
	b.hi	.LBB6_9
// %bb.4:
	add	x9, x9, #1024
	cmp	x9, x8
	b.lo	.LBB6_9
// %bb.5:
	//APP
	mrs	x9, SP_EL0
	//NO_APP
	ldr	x9, [x9, #56]
	cmp	x8, x9
	b.lo	.LBB6_9
// %bb.6:
	add	x9, x9, #4, lsl #12             // =16384
	add	x10, x8, #20
	cmp	x10, x9
	b.hi	.LBB6_9
// %bb.7:
	ldr	w8, [x8, #8]
	cmp	w8, #515
	b.ne	.LBB6_2
// %bb.8:
	ldr	x8, [x1, #256]
	mov	w9, #-107
	mov	w0, #1
	add	x8, x8, #4
	str	x9, [x1, #168]
	str	x8, [x1, #256]
.LBB6_9:
	ret
.Lfunc_end6:
	.size	disconnected, .Lfunc_end6-disconnected
	.cfi_endproc
                                        // -- End function
	.p2align	2                               // -- Begin function read_result
	.type	read_result,@function
	.word	2797493721                      // @read_result
                                        // 0xa6be5dd9
read_result:
	.cfi_startproc
// %bb.0:
	ldr	x8, [x1]
	tbnz	w8, #31, .LBB7_7
// %bb.1:
	ldr	w8, [x0, #132]
	mov	w10, #764
	ldr	x9, [x1, #248]
	mov	w11, #772
	cmp	w8, #32
	ldr	w8, [x9, x8]
	csel	x9, x11, x10, eq
	ldr	x10, [x1, #160]
	ldr	w9, [x10, x9]
	cmp	w8, w9
	b.eq	.LBB7_4
// %bb.2:
	//APP
.Ltmp14:
	b	.LBB7_12
.Ltmp15:
	.section	.altinstructions,"a",@progbits
.Ltmp16:
	.word	.Ltmp14-.Ltmp16
.Ltmp17:
	.word	alt_cb_patch_nops-.Ltmp17
	.hword	32794
	.byte	.Ltmp15-.Ltmp14
	.byte	.Ltmp18-.Ltmp19
	.text

.Ltmp19:
.Ltmp18:

	//NO_APP
// %bb.3:
	mov	w9, #1
	adrp	x10, stale_avoided
	add	x10, x10, :lo12:stale_avoided
	//APP
	stadd	x9, [x10]

	//NO_APP
.LBB7_4:
	ldr	w9, [x0, #128]
	cmp	w9, #30
	b.hi	.LBB7_9
// %bb.5:
	str	x8, [x1, x9, lsl #3]
	ldr	x8, [x1, #256]
	add	x8, x8, #4
	str	x8, [x1, #256]
	//APP
.Ltmp20:
	b	.LBB7_10
.Ltmp21:
	.section	.altinstructions,"a",@progbits
.Ltmp22:
	.word	.Ltmp20-.Ltmp22
.Ltmp23:
	.word	alt_cb_patch_nops-.Ltmp23
	.hword	32794
	.byte	.Ltmp21-.Ltmp20
	.byte	.Ltmp24-.Ltmp25
	.text

.Ltmp25:
.Ltmp24:

	//NO_APP
// %bb.6:
	mov	w8, #1
	adrp	x9, delivered
	add	x9, x9, :lo12:delivered
	//APP
	stadd	x8, [x9]

	//NO_APP
	mov	w0, #1
	ret
.LBB7_7:
	sxtw	x8, w8
	str	x8, [x1]
	ldr	x8, [x0, #40]
	ldr	w9, [x0, #56]
	ldr	w10, [x0, #136]
	sub	x8, x8, x9
	add	x8, x8, x10
	str	x8, [x1, #256]
	//APP
.Ltmp26:
	b	.LBB7_11
.Ltmp27:
	.section	.altinstructions,"a",@progbits
.Ltmp28:
	.word	.Ltmp26-.Ltmp28
.Ltmp29:
	.word	alt_cb_patch_nops-.Ltmp29
	.hword	32794
	.byte	.Ltmp27-.Ltmp26
	.byte	.Ltmp30-.Ltmp31
	.text

.Ltmp31:
.Ltmp30:

	//NO_APP
// %bb.8:
	mov	w8, #1
	adrp	x9, errors
	add	x9, x9, :lo12:errors
	//APP
	stadd	x8, [x9]

	//NO_APP
	mov	w0, #1
	ret
.LBB7_9:
	brk	#0x5512
.LBB7_10:                               // Block address taken
                                        // Label of block must be emitted
	adrp	x8, delivered
	add	x8, x8, :lo12:delivered
	//APP
	// atomic64_add
	prfm	pstl1strm, [x8]
.Ltmp32:
	ldxr	x9, [x8]
	add	x9, x9, #1
	stxr	w10, x9, [x8]
	cbnz	w10, .Ltmp32
	//NO_APP
	mov	w0, #1
	ret
.LBB7_11:                               // Block address taken
                                        // Label of block must be emitted
	adrp	x8, errors
	add	x8, x8, :lo12:errors
	//APP
	// atomic64_add
	prfm	pstl1strm, [x8]
.Ltmp33:
	ldxr	x9, [x8]
	add	x9, x9, #1
	stxr	w10, x9, [x8]
	cbnz	w10, .Ltmp33
	//NO_APP
	mov	w0, #1
	ret
.LBB7_12:                               // Block address taken
                                        // Label of block must be emitted
	adrp	x9, stale_avoided
	add	x9, x9, :lo12:stale_avoided
	//APP
	// atomic64_add
	prfm	pstl1strm, [x9]
.Ltmp34:
	ldxr	x10, [x9]
	add	x10, x10, #1
	stxr	w11, x10, [x9]
	cbnz	w11, .Ltmp34
	//NO_APP
	b	.LBB7_4
.Lfunc_end7:
	.size	read_result, .Lfunc_end7-read_result
	.cfi_endproc
                                        // -- End function
	.p2align	2                               // -- Begin function remove_all
	.type	remove_all,@function
remove_all:                             // @remove_all
	.cfi_startproc
// %bb.0:
	hint	#25
	.cfi_negate_ra_state
	stp	x29, x30, [sp, #-48]!           // 16-byte Folded Spill
	.cfi_def_cfa_offset 48
	stp	x22, x21, [sp, #16]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #32]             // 16-byte Folded Spill
	mov	x29, sp
	.cfi_def_cfa w29, 48
	.cfi_offset w19, -8
	.cfi_offset w20, -16
	.cfi_offset w21, -24
	.cfi_offset w22, -32
	.cfi_offset w30, -40
	.cfi_offset w29, -48
	.cfi_remember_state
	adrp	x20, registered
	adrp	x9, ready
	ldr	w8, [x20, :lo12:registered]
	strb	wzr, [x9, :lo12:ready]
	sub	w21, w8, #1
	cmp	w21, #3
	b.lt	.LBB8_5
// %bb.1:
	sub	w22, w8, #4
	mov	w8, #144
	adrp	x9, sites
	add	x9, x9, :lo12:sites
	umaddl	x19, w22, w8, x9
.LBB8_2:                                // =>This Inner Loop Header: Depth=1
	cmp	w22, #25
	b.hs	.LBB8_11
// %bb.3:                               //   in Loop: Header=BB8_2 Depth=1
	mov	x0, x19
	bl	unregister_kprobe
	sub	x19, x19, #144
	sub	w21, w21, #1
	cmp	w21, #2
	b.gt	.LBB8_2
// %bb.4:
	ldr	w8, [x20, :lo12:registered]
.LBB8_5:
	cmp	w8, #3
	mov	w9, #3
	csel	w8, w8, w9, lt
	subs	w19, w8, #1
	b.mi	.LBB8_10
// %bb.6:
	mov	w21, w19
	adrp	x22, core
	add	x22, x22, :lo12:core
.LBB8_7:                                // =>This Inner Loop Header: Depth=1
	cmp	w19, #2
	b.hi	.LBB8_11
// %bb.8:                               //   in Loop: Header=BB8_7 Depth=1
	cmp	w21, #2
	b.hi	.LBB8_12
// %bb.9:                               //   in Loop: Header=BB8_7 Depth=1
	ldr	x0, [x22, w21, uxtw #3]
	bl	unregister_kprobe
	subs	w21, w21, #1
	b.pl	.LBB8_7
.LBB8_10:
	str	wzr, [x20, :lo12:registered]
	.cfi_def_cfa wsp, 48
	ldp	x20, x19, [sp, #32]             // 16-byte Folded Reload
	ldp	x22, x21, [sp, #16]             // 16-byte Folded Reload
	ldp	x29, x30, [sp], #48             // 16-byte Folded Reload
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
.LBB8_11:
	.cfi_restore_state
	brk	#0x5512
.LBB8_12:
	brk	#0x1
.Lfunc_end8:
	.size	remove_all, .Lfunc_end8-remove_all
	.cfi_endproc
                                        // -- End function
	.type	__param_str_captured,@object    // @__param_str_captured
	.section	.rodata,"a",@progbits
__param_str_captured:
	.asciz	"captured"
	.size	__param_str_captured, 9

	.type	counter_ops,@object             // @counter_ops
	.p2align	3, 0x0
counter_ops:
	.word	0                               // 0x0
	.zero	4
	.xword	0
	.xword	get_counter
	.xword	0
	.size	counter_ops, 32

	.type	captured,@object                // @captured
	.local	captured
	.comm	captured,8,8
	.type	__param_captured,@object        // @__param_captured
	.section	__param,"a",@progbits
	.p2align	3, 0x0
__param_captured:
	.xword	__param_str_captured
	.xword	__this_module
	.xword	counter_ops
	.hword	292                             // 0x124
	.byte	255                             // 0xff
	.byte	0                               // 0x0
	.zero	4
	.xword	captured
	.size	__param_captured, 40

	.type	__param_str_copied,@object      // @__param_str_copied
	.section	.rodata,"a",@progbits
__param_str_copied:
	.asciz	"copied"
	.size	__param_str_copied, 7

	.type	copied,@object                  // @copied
	.local	copied
	.comm	copied,8,8
	.type	__param_copied,@object          // @__param_copied
	.section	__param,"a",@progbits
	.p2align	3, 0x0
__param_copied:
	.xword	__param_str_copied
	.xword	__this_module
	.xword	counter_ops
	.hword	292                             // 0x124
	.byte	255                             // 0xff
	.byte	0                               // 0x0
	.zero	4
	.xword	copied
	.size	__param_copied, 40

	.type	__param_str_delivered,@object   // @__param_str_delivered
	.section	.rodata,"a",@progbits
__param_str_delivered:
	.asciz	"delivered"
	.size	__param_str_delivered, 10

	.type	delivered,@object               // @delivered
	.local	delivered
	.comm	delivered,8,8
	.type	__param_delivered,@object       // @__param_delivered
	.section	__param,"a",@progbits
	.p2align	3, 0x0
__param_delivered:
	.xword	__param_str_delivered
	.xword	__this_module
	.xword	counter_ops
	.hword	292                             // 0x124
	.byte	255                             // 0xff
	.byte	0                               // 0x0
	.zero	4
	.xword	delivered
	.size	__param_delivered, 40

	.type	__param_str_errors,@object      // @__param_str_errors
	.section	.rodata,"a",@progbits
__param_str_errors:
	.asciz	"errors"
	.size	__param_str_errors, 7

	.type	errors,@object                  // @errors
	.local	errors
	.comm	errors,8,8
	.type	__param_errors,@object          // @__param_errors
	.section	__param,"a",@progbits
	.p2align	3, 0x0
__param_errors:
	.xword	__param_str_errors
	.xword	__this_module
	.xword	counter_ops
	.hword	292                             // 0x124
	.byte	255                             // 0xff
	.byte	0                               // 0x0
	.zero	4
	.xword	errors
	.size	__param_errors, 40

	.type	__param_str_stale_avoided,@object // @__param_str_stale_avoided
	.section	.rodata,"a",@progbits
__param_str_stale_avoided:
	.asciz	"stale_avoided"
	.size	__param_str_stale_avoided, 14

	.type	stale_avoided,@object           // @stale_avoided
	.local	stale_avoided
	.comm	stale_avoided,8,8
	.type	__param_stale_avoided,@object   // @__param_stale_avoided
	.section	__param,"a",@progbits
	.p2align	3, 0x0
__param_stale_avoided:
	.xword	__param_str_stale_avoided
	.xword	__this_module
	.xword	counter_ops
	.hword	292                             // 0x124
	.byte	255                             // 0xff
	.byte	0                               // 0x0
	.zero	4
	.xword	stale_avoided
	.size	__param_stale_avoided, 40

	.type	__param_str_ready,@object       // @__param_str_ready
	.section	.rodata,"a",@progbits
__param_str_ready:
	.asciz	"ready"
	.size	__param_str_ready, 6

	.type	ready,@object                   // @ready
	.local	ready
	.comm	ready,1,4
	.type	__param_ready,@object           // @__param_ready
	.section	__param,"a",@progbits
	.p2align	3, 0x0
__param_ready:
	.xword	__param_str_ready
	.xword	__this_module
	.xword	param_ops_bool
	.hword	292                             // 0x124
	.byte	255                             // 0xff
	.byte	0                               // 0x0
	.zero	4
	.xword	ready
	.size	__param_ready, 40

	.type	__UNIQUE_ID_readytype406,@object // @__UNIQUE_ID_readytype406
	.section	.modinfo,"a",@progbits
__UNIQUE_ID_readytype406:
	.asciz	"parmtype=ready:bool"
	.size	__UNIQUE_ID_readytype406, 20

	.type	__param_str_missed,@object      // @__param_str_missed
	.section	.rodata,"a",@progbits
__param_str_missed:
	.asciz	"missed"
	.size	__param_str_missed, 7

	.type	missed_ops,@object              // @missed_ops
	.p2align	3, 0x0
missed_ops:
	.word	0                               // 0x0
	.zero	4
	.xword	0
	.xword	get_missed
	.xword	0
	.size	missed_ops, 32

	.type	__param_missed,@object          // @__param_missed
	.section	__param,"a",@progbits
	.p2align	3, 0x0
__param_missed:
	.xword	__param_str_missed
	.xword	__this_module
	.xword	missed_ops
	.hword	292                             // 0x124
	.byte	255                             // 0xff
	.byte	0                               // 0x0
	.zero	4
	.zero	8
	.size	__param_missed, 40

	.type	__UNIQUE_ID___addressable_init_module414,@object // @__UNIQUE_ID___addressable_init_module414
	.section	.init.data,"aw",@progbits
	.p2align	3
__UNIQUE_ID___addressable_init_module414:
	.xword	init_module
	.size	__UNIQUE_ID___addressable_init_module414, 8

	.type	__UNIQUE_ID___addressable_cleanup_module415,@object // @__UNIQUE_ID___addressable_cleanup_module415
	.section	.exit.data,"aw",@progbits
	.p2align	3
__UNIQUE_ID___addressable_cleanup_module415:
	.xword	cleanup_module
	.size	__UNIQUE_ID___addressable_cleanup_module415, 8

	.type	__UNIQUE_ID_license416,@object  // @__UNIQUE_ID_license416
	.section	.modinfo,"a",@progbits
__UNIQUE_ID_license416:
	.asciz	"license=GPL"
	.size	__UNIQUE_ID_license416, 12

	.type	__UNIQUE_ID_description417,@object // @__UNIQUE_ID_description417
__UNIQUE_ID_description417:
	.asciz	"description=Temporary qti 0x203 result snapshot under native transaction mutex"
	.size	__UNIQUE_ID_description417, 79

	.type	.L.str,@object                  // @.str
	.section	.rodata.str1.1,"aMS",@progbits,1
.L.str:
	.asciz	"%ld\n"
	.size	.L.str, 5

	.type	capture,@object                 // @capture
	.data
	.p2align	3, 0x0
capture:
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.2
	.word	124                             // 0x7c
	.zero	4
	.xword	capture_request
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.size	capture, 128

	.type	snapshot,@object                // @snapshot
	.p2align	3, 0x0
snapshot:
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.2
	.word	172                             // 0xac
	.zero	4
	.xword	copy_locked
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.size	snapshot, 128

	.type	offline,@object                 // @offline
	.p2align	3, 0x0
offline:
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.2
	.word	80                              // 0x50
	.zero	4
	.xword	disconnected
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.size	offline, 128

	.type	sites,@object                   // @sites
	.p2align	3, 0x0
sites:
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.3
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.4
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.5
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.6
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.7
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.8
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.9
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.10
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.11
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.12
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.13
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.14
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.15
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.16
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.17
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.18
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.19
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.20
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.21
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	8                               // 0x8
	.word	16                              // 0x10
	.word	112                             // 0x70
	.word	3108175496                      // 0xb942fe88
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.22
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.23
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.24
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.25
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.26
	.word	80                              // 0x50
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	3                               // 0x3
	.word	16                              // 0x10
	.word	104                             // 0x68
	.word	3108175491                      // 0xb942fe83
	.zero	16
	.zero	16
	.xword	0                               // 0x0
	.xword	0
	.xword	.L.str.27
	.word	1048                            // 0x418
	.zero	4
	.xword	read_result
	.xword	0
	.word	0                               // 0x0
	.zero	4
	.zero	32
	.word	2                               // 0x2
	.zero	4
	.word	9                               // 0x9
	.word	32                              // 0x20
	.word	1852                            // 0x73c
	.word	3108177545                      // 0xb9430689
	.size	sites, 3600

	.type	.L.str.1,@object                // @.str.1
	.section	.rodata.str1.1,"aMS",@progbits,1
.L.str.1:
	.asciz	"%lu\n"
	.size	.L.str.1, 5

	.type	.L.str.2,@object                // @.str.2
.L.str.2:
	.asciz	"qti_battery_charger:battery_chg_write"
	.size	.L.str.2, 38

	.type	.L.str.3,@object                // @.str.3
.L.str.3:
	.asciz	"qti_battery_charger:charge_en_show"
	.size	.L.str.3, 35

	.type	.L.str.4,@object                // @.str.4
.L.str.4:
	.asciz	"qti_battery_charger:wls_higher_priority_show"
	.size	.L.str.4, 45

	.type	.L.str.5,@object                // @.str.5
.L.str.5:
	.asciz	"qti_battery_charger:en_ext_power_show"
	.size	.L.str.5, 38

	.type	.L.str.6,@object                // @.str.6
.L.str.6:
	.asciz	"qti_battery_charger:charger_type_show"
	.size	.L.str.6, 38

	.type	.L.str.7,@object                // @.str.7
.L.str.7:
	.asciz	"qti_battery_charger:normalcharger_otg_enable_show"
	.size	.L.str.7, 50

	.type	.L.str.8,@object                // @.str.8
.L.str.8:
	.asciz	"qti_battery_charger:normalcharger_boost_ilim_show"
	.size	.L.str.8, 50

	.type	.L.str.9,@object                // @.str.9
.L.str.9:
	.asciz	"qti_battery_charger:normalcharger_term_enable_show"
	.size	.L.str.9, 51

	.type	.L.str.10,@object               // @.str.10
.L.str.10:
	.asciz	"qti_battery_charger:normalcharger_term_current_show"
	.size	.L.str.10, 52

	.type	.L.str.11,@object               // @.str.11
.L.str.11:
	.asciz	"qti_battery_charger:normalcharger_pre_enable_show"
	.size	.L.str.11, 50

	.type	.L.str.12,@object               // @.str.12
.L.str.12:
	.asciz	"qti_battery_charger:normalcharger_pre_current_show"
	.size	.L.str.12, 51

	.type	.L.str.13,@object               // @.str.13
.L.str.13:
	.asciz	"qti_battery_charger:normalcharger_charge_status_show"
	.size	.L.str.13, 53

	.type	.L.str.14,@object               // @.str.14
.L.str.14:
	.asciz	"qti_battery_charger:is_present_show"
	.size	.L.str.14, 36

	.type	.L.str.15,@object               // @.str.15
.L.str.15:
	.asciz	"qti_battery_charger:qc_cap_show"
	.size	.L.str.15, 32

	.type	.L.str.16,@object               // @.str.16
.L.str.16:
	.asciz	"qti_battery_charger:qc_request_show"
	.size	.L.str.16, 36

	.type	.L.str.17,@object               // @.str.17
.L.str.17:
	.asciz	"qti_battery_charger:die_temp_threshold_show"
	.size	.L.str.17, 44

	.type	.L.str.18,@object               // @.str.18
.L.str.18:
	.asciz	"qti_battery_charger:icl_show"
	.size	.L.str.18, 29

	.type	.L.str.19,@object               // @.str.19
.L.str.19:
	.asciz	"qti_battery_charger:ichg_show"
	.size	.L.str.19, 30

	.type	.L.str.20,@object               // @.str.20
.L.str.20:
	.asciz	"qti_battery_charger:vchg_show"
	.size	.L.str.20, 30

	.type	.L.str.21,@object               // @.str.21
.L.str.21:
	.asciz	"qti_battery_charger:real_icl_show"
	.size	.L.str.21, 34

	.type	.L.str.22,@object               // @.str.22
.L.str.22:
	.asciz	"qti_battery_charger:usb_real_voltage_show"
	.size	.L.str.22, 42

	.type	.L.str.23,@object               // @.str.23
.L.str.23:
	.asciz	"qti_battery_charger:wls_real_voltage_show"
	.size	.L.str.23, 42

	.type	.L.str.24,@object               // @.str.24
.L.str.24:
	.asciz	"qti_battery_charger:no_batt_charge_enable_show"
	.size	.L.str.24, 47

	.type	.L.str.25,@object               // @.str.25
.L.str.25:
	.asciz	"qti_battery_charger:no_batt_params_valid_show"
	.size	.L.str.25, 46

	.type	.L.str.26,@object               // @.str.26
.L.str.26:
	.asciz	"qti_battery_charger:qph2_enable_show"
	.size	.L.str.26, 37

	.type	.L.str.27,@object               // @.str.27
.L.str.27:
	.asciz	"qti_battery_charger:charge_io_ctrl_ioctl"
	.size	.L.str.27, 41

	.type	core,@object                    // @core
	.section	.rodata,"a",@progbits
	.p2align	3, 0x0
core:
	.xword	capture
	.xword	snapshot
	.xword	offline
	.size	core, 24

	.type	core_op,@object                 // @core_op
	.p2align	2, 0x0
core_op:
	.word	704644085                       // 0x2a0003f5
	.word	2853372896                      // 0xaa1303e0
	.word	706675701                       // 0x2a1f03f5
	.size	core_op, 12

	.type	registered,@object              // @registered
	.local	registered
	.comm	registered,4,4
	.type	.L.str.28,@object               // @.str.28
	.section	.rodata.str1.1,"aMS",@progbits,1
.L.str.28:
	.asciz	"\0016x6_query_snapshot: ready 25 readers, thresholds untouched\n"
	.size	.L.str.28, 61

	.type	.L.str.29,@object               // @.str.29
.L.str.29:
	.asciz	"\0013x6_query_snapshot: refused %d\n"
	.size	.L.str.29, 33

	.type	.L.str.30,@object               // @.str.30
.L.str.30:
	.asciz	"\0016x6_query_snapshot: removed\n"
	.size	.L.str.30, 30

	.section	".note.GNU-stack","",@progbits
	.addrsig
	.addrsig_sym init_module
	.addrsig_sym cleanup_module
	.addrsig_sym get_counter
	.addrsig_sym get_missed
	.addrsig_sym capture_request
	.addrsig_sym copy_locked
	.addrsig_sym disconnected
	.addrsig_sym read_result
	.addrsig_sym __param_str_captured
	.addrsig_sym __this_module
	.addrsig_sym counter_ops
	.addrsig_sym captured
	.addrsig_sym __param_captured
	.addrsig_sym __param_str_copied
	.addrsig_sym copied
	.addrsig_sym __param_copied
	.addrsig_sym __param_str_delivered
	.addrsig_sym delivered
	.addrsig_sym __param_delivered
	.addrsig_sym __param_str_errors
	.addrsig_sym errors
	.addrsig_sym __param_errors
	.addrsig_sym __param_str_stale_avoided
	.addrsig_sym stale_avoided
	.addrsig_sym __param_stale_avoided
	.addrsig_sym __param_str_ready
	.addrsig_sym param_ops_bool
	.addrsig_sym ready
	.addrsig_sym __param_ready
	.addrsig_sym __UNIQUE_ID_readytype406
	.addrsig_sym __param_str_missed
	.addrsig_sym missed_ops
	.addrsig_sym __param_missed
	.addrsig_sym __UNIQUE_ID___addressable_init_module414
	.addrsig_sym __UNIQUE_ID___addressable_cleanup_module415
	.addrsig_sym __UNIQUE_ID_license416
	.addrsig_sym __UNIQUE_ID_description417
	.addrsig_sym capture
	.addrsig_sym snapshot
	.addrsig_sym offline
	.addrsig_sym sites
