.text
.global row_bridge
row_bridge:
 bti c
 stp x29,x30,[sp,#-16]!
 mov x0,x19
 bl power_row
 ldp x29,x30,[sp],#16
 b previous
