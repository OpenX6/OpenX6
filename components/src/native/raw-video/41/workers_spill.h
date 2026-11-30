
static inline uint16x8_t read8(const uint8_t *raw){
 const uint8x8_t hi={0,1,2,3,5,6,7,8},lo={4,4,4,4,9,9,9,9};const int8x8_t shifts={0,-2,-4,-6,0,-2,-4,-6};
 uint16_t tail;memcpy(&tail,raw+8,2);uint8x16_t b=vcombine_u8(vld1_u8(raw),vcreate_u8(tail));return vorrq_u16(vshll_n_u8(vqtbl1_u8(b,hi),2),vmovl_u8(vand_u8(vshl_u8(vqtbl1_u8(b,lo),shifts),vdup_n_u8(3))));
}
#include "levels.h"
#include "fast3.h"
#include "tail.h"
#include "counter.h"
static uint64_t breakdown[8][2],times[8][3];
static _Atomic unsigned next_stripe;static unsigned stripe_end;
static void *worker(void *arg){
 Lane *l=arg;uint16_t history[2*W];
 for(;;){pthread_barrier_wait(&begin);if(!job)break;uint64_t start=ns();unsigned lane;
  while((lane=atomic_fetch_add_explicit(&next_stripe,1,memory_order_relaxed))<stripe_end){
   const uint16_t *raw=(uint16_t*)job->raw[lane/stripes]+(size_t)(lane%stripes)*height*W;
   unsigned tails=0;uint64_t pt=0,bt=0;uint8_t *out=job->out[lane];
   uint32_t bytes=pack_rice(raw,out+4,history,&tails,&pt,&bt);size_t tailbytes=tails?write_tails(raw,(size_t)height*W,out+4+bytes):0;if(bytes+4+tailbytes>cap)die("RAW14 size");
   memcpy(out,&bytes,4);job->len[lane]=bytes+4+tailbytes;
  }
  counters[l->lane]=(Totals){ns()-start,0,0,0};pthread_barrier_wait(&end);
 }return NULL;
}
