#define HOST_TEST
#include "x6_query_snapshot.c"
int main(void){
 unsigned char dev[2048]={0};int i,j;unsigned tests=0;
 for(i=0;i<ARRAY_SIZE(sites);i++)for(j=0;j<100;j++){
  struct site *s=&sites[i]; struct pt_regs r={0};
  unsigned long caller=(unsigned long)stackmem+4096;
  unsigned long req=caller+s->stack-16;
  u32 *q=(u32*)req;u32 value=j*97;
  q[0]=0x800a;q[1]=1;q[2]=0x203;q[3]=35;q[4]=0;
  r.sp=caller-64;r.regs[21]=req;r.regs[22]=20;r.regs[20]=(unsigned long)dev;
  capture_request(&capture,&r);assert(r.regs[22]==req);
  r.regs[21]=0;*(u32*)(dev+0x304)=value;copy_locked(&snapshot,&r);assert(q[4]==value);
  // A competing transaction overwrites the global cache after unlock.
  *(u32*)(dev+0x304)=value+50000;
  r.sp=caller;r.regs[20]=(unsigned long)dev+(s->stack==32?0:8);r.regs[0]=0;r.pc=0x10000+s->kp.offset;
  s->kp.addr=(u32*)r.pc;
  assert(read_result(&s->kp,&r)==1);assert(r.regs[s->dest]==value);assert(r.pc==0x10004+s->kp.offset);tests++;
  // Failed transport must return its error, not format the cached result.
  r.regs[0]=(u32)-ETIMEDOUT;r.pc=(unsigned long)s->kp.addr;
  assert(read_result(&s->kp,&r)==1);assert(r.pc==0x10000+s->error_offset);assert((long)r.regs[0]==-ETIMEDOUT);tests++;
 }
 {struct pt_regs r={0};r.sp=(unsigned long)stackmem+4032;r.regs[21]=r.sp+64;r.regs[22]=20;
  u32*q=(u32*)r.regs[21];q[2]=0x203;r.pc=100;
  assert(disconnected(&offline,&r)==1 && r.pc==104 && (s32)r.regs[21]==-ENOTCONN);tests++;
  r.regs[21]=(unsigned long)q;q[2]=0x204;r.regs[22]=20;
  capture_request(&capture,&r);assert(r.regs[22]==0);tests++;
  r.regs[22]=20;copy_locked(&snapshot,&r);tests++; // old in-flight length never dereferenced
  r.regs[22]=20;r.regs[21]=0;capture_request(&capture,&r);assert(r.regs[22]==0);tests++;
 }
 assert(copied.v==2500 && delivered.v==2500 && stale_avoided.v==2500 && errors.v==2500);
 printf("{\"handler_checks\":%u,\"sites\":25,\"interleaved_overwrites_preserved\":2500,\"error_paths\":2500}\n",tests);
}
