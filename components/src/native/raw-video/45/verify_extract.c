#define _GNU_SOURCE
#include <arm_neon.h>
#include <pthread.h>
#include <stdatomic.h>
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <sys/mman.h>
#define P "/run/x5-fullscale-write/"
#define RAW10 1
static int W=6016,height=32,H=6016,stripes=188;
static uint8_t *input,**out,*saved_raw[2],**saved_out[2];
static size_t *sizes,*saved_sizes[2];
static atomic_int next;static pthread_barrier_t begin,end;
static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
static FILE *logfile;static unsigned frames[2];static int maxwaiting;static atomic_int waiting;
static void die(const char*x){perror(x);_exit(90);}
static uint64_t ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static inline uint16x8_t read8(const uint8_t *raw){const uint8x8_t hi={0,1,2,3,5,6,7,8},lo={4,4,4,4,9,9,9,9};const int8x8_t shifts={0,-2,-4,-6,0,-2,-4,-6};uint8x16_t b=vld1q_u8(raw);return vorrq_u16(vshll_n_u8(vqtbl1_u8(b,hi),2),vmovl_u8(vand_u8(vshl_u8(vqtbl1_u8(b,lo),shifts),vdup_n_u8(3))));}
#include "packed.h"
#define FIXED_CODEC 1
#define FIXED_PREDICTOR 0
#define FIXED_ENTROPY 0
#define FIXED_QSTEP 2
#define FIXED_FLOOR 84
#include "variants.h"

#include <fcntl.h>
#include <sys/stat.h>
#include <arm_acle.h>
static uint32_t rd32(const uint8_t*p){uint32_t v;memcpy(&v,p,4);return v;}static uint64_t rd64(const uint8_t*p){uint64_t v;memcpy(&v,p,8);return v;}
static uint32_t crc32c(const uint8_t*p,size_t n){uint32_t c=~0u;while(n>=8){uint64_t v;memcpy(&v,p,8);c=__crc32cd(c,v);p+=8;n-=8;}while(n--)c=__crc32cb(c,*p++);return ~c;}
static uint32_t pixel_crc_update(uint32_t c,const uint8_t*p,size_t n){while(n>=8){uint64_t v;memcpy(&v,p,8);c=__crc32cd(c,v);p+=8;n-=8;}while(n--)c=__crc32cb(c,*p++);return c;}
int main(int argc,char**argv){if(argc!=5)return 2;int fd=open(argv[1],O_RDONLY|O_DIRECT);struct stat st;if(fd<0||fstat(fd,&st))die("source");uint8_t*h,*p;if(posix_memalign((void**)&h,4096,4096)||posix_memalign((void**)&p,4096,56*1024*1024))die("allocation");uint16_t*raw=malloc(W*height*2);int want[2]={atoi(argv[3]),atoi(argv[4])},selected[2]={0,0};unsigned seq=0,seen[2]={0};uint64_t off=0,begin=ns();setvbuf(stdout,0,_IOLBF,0);
while(off<(uint64_t)st.st_size){if(pread(fd,h,4096,off)!=4096||memcmp(h,"X6F6Q02",8))die("record header");unsigned len=rd32(h+12),payload=rd32(h+16),eye=rd32(h+20),req=rd32(h+24);if(rd32(h+8)!=2||rd32(h+28)!=seq||rd32(h+32)!=6000||rd32(h+36)!=6000||rd32(h+40)!=6016||rd32(h+44)!=188||rd32(h+48)!=2||rd32(h+52)!=84||rd32(h+56)!=896||rd32(h+80)!=0||rd32(h+84)!=0||rd32(h+88)!=83||eye>1||len%4096||len<4096||len>56*1024*1024||payload>len-4096||off+len>(uint64_t)st.st_size)die("schema");
 if(pread(fd,p,len-4096,off+4096)!=(ssize_t)(len-4096))die("record read");if(crc32c(p,payload)!=rd32(h+60))die("disk crc mismatch");
 uint32_t rawcrc=~0u;int first_record=seen[eye]++==0;int extract=(int)req==want[eye],self=!strcmp(argv[2],"self");FILE*out=0;if(extract){char name[1024];snprintf(name,sizeof(name),"%s-CAM%u.u16",argv[2],eye);out=fopen(name,"wb");if(!out)die("decoded output");}
 size_t at=0;for(int n=0;n<188;n++){unsigned size=rd32(h+128+n*4);if(at+4+size>payload||rd32(p+at)!=size)die("stripe size");if(extract||self||first_record){unpack_variant(p+at+4,size,raw);for(int y=0;y<32;y++){int globaly=n*32+y;for(int x=0;x<6016;x++){unsigned v=raw[y*6016+x];if(v>1023||(self&&v))die("decoded range");if((globaly>=6000||x>=6000)&&v)die("padding");}if(globaly<6000)rawcrc=pixel_crc_update(rawcrc,(const uint8_t*)(raw+y*6016),6000*2);if(out&&globaly<6000&&fwrite(raw+y*6016,2,6000,out)!=6000)die("output write");}}at+=4+size;}
 if(at!=payload)die("stripe total");if(out){if(fclose(out))die("output close");selected[eye]++;}
 if(extract||self||first_record)printf("decoded_pixels_crc,%u,%u,%u,first=%d,selected=%d\n",eye,req,~rawcrc,first_record,extract);
printf("record,%u,%u,%u,%llu,%u,%u,%u,%llu,%llu\n",seq,eye,req,(unsigned long long)off,len,payload,rd32(h+60),(unsigned long long)rd64(h+64),(unsigned long long)rd64(h+72));off+=len;seq++;
}
if(close(fd))die("close");if(want[0]>=0&&selected[0]!=1)die("eye0 extraction count");if(want[1]>=0&&selected[1]!=1)die("eye1 extraction count");printf("verified_records,%u,bytes=%llu,elapsed_s=%.6f,extracted=%d/%d\n",seq,(unsigned long long)off,(ns()-begin)/1e9,selected[0],selected[1]);return 0;}
