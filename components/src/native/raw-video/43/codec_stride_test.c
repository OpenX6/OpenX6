#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <arm_neon.h>
#define W 3968
#define RAW_STRIDE 6160U
static int height=248;
static void die(const char*s){fprintf(stderr,"%s\n",s);exit(1);}
static inline uint16x8_t read8(const uint8_t*raw){const uint8x8_t hi={0,1,2,3,5,6,7,8},lo={4,4,4,4,9,9,9,9};const int8x8_t shift={0,-2,-4,-6,0,-2,-4,-6};uint16_t t;memcpy(&t,raw+8,2);uint8x16_t b=vcombine_u8(vld1_u8(raw),vcreate_u8(t));return vorrq_u16(vshll_n_u8(vqtbl1_u8(b,hi),2),vmovl_u8(vand_u8(vshl_u8(vqtbl1_u8(b,lo),shift),vdup_n_u8(3))));}
#include "packed.h"
int main(){size_t n=W*height;uint8_t *raw=calloc(height*RAW_STRIDE,1),*out=malloc(n*4+65536);uint16_t *decoded=malloc(n*2),*hist=malloc(W*4);uint32_t rng=17;
for(int test=0;test<4;test++){
 memset(raw,0,height*RAW_STRIDE);for(size_t i=0;i<n;i++){rng^=rng<<13;rng^=rng>>17;rng^=rng<<5;unsigned v=test==0?64:test==1?((i/W)%1024):test==2?(i%2?1023:0):(rng&1023);raw[(i/W)*RAW_STRIDE+(i%W)/4*5+i%4]=v>>2;raw[(i/W)*RAW_STRIDE+(i%W)/4*5+4]|=(v&3)<<(2*(i%4));}
 unsigned tails=0;uint64_t a=0,b=0;size_t bytes=pack_rice(raw,out,hist,&tails,&a,&b);unpack_rice(out,bytes,decoded);if(tails)die("tail");
 for(size_t i=0;i<n;i++){const uint8_t*q=raw+(i/W)*RAW_STRIDE+(i%W)/4*5;unsigned ref=q[i%4]*4+((q[4]>>(2*(i%4)))&3);if(ref!=decoded[i])die("roundtrip");}
 printf("case %d: %zu pixels exact, %zu bytes\n",test,n,bytes);
}return 0;}
