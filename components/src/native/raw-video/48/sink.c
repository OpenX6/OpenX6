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
#define P "./"
#define RAW10 1
#ifndef WIDTH
#define WIDTH 4608
#define SW 4608
#define SS 5760
#endif
static int test_mode;
static int W=WIDTH,height=32,H=3968,stripes=124;
static uint8_t *input,**out,**scratch_out,*saved_raw[2],**saved_out[2];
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
#include <math.h>
#include "disk.h"
static void *worker(void *unused){uint16_t *hist=malloc(W*4);if(!hist)die("hist");for(;;){pthread_barrier_wait(&begin);int n;while((n=atomic_fetch_add(&next,1))<stripes){unsigned tails=0;uint64_t a=0,b=0;sizes[n]=pack_variant(input+(size_t)n*height*SS,out[n],hist,&tails,&a,&b);}pthread_barrier_wait(&end);}return 0;}
static __thread int eye=-1,id=-1;static __thread FILE *sink;static __thread size_t length;
static void (*post)(void*,void*,void*);
static __thread void *raw_handle;
static __thread struct {int valid,e,req;void *handle;struct slot *s;} pending_release;
static void (*original_release)(void*,void*);
static void returned_hook(void *manager,void *handle){
 original_release(manager,handle);
 if(pending_release.valid){
  if(pending_release.handle!=handle)die("RAW return identity");
  uint64_t released=ns();publish_released(pending_release.s,pending_release.e,pending_release.req,released);
  pending_release.valid=0;
 }
}
static void install_release_hook(void){
 Dl_info d;if(!dladdr((void*)post,&d)||!d.dli_fbase)die("native executable base");
 uint8_t *base=d.dli_fbase;uint32_t *call=(uint32_t*)(base+0x2052c);
 if(*call!=0x940015e9u)die("return call instruction");
 original_release=(void*)(base+0x25cd0);
 uint8_t *stub=mmap(base+0x80000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(stub==MAP_FAILED)die("return hook allocation");
 intptr_t delta=stub-(uint8_t*)call;
 if((delta&3)||delta<-(1<<27)||delta>=(1<<27))die("return hook branch range");
 ((uint32_t*)stub)[0]=0x58000050;((uint32_t*)stub)[1]=0xd61f0200;
 void *fn=(void*)returned_hook;memcpy(stub+8,&fn,8);
 __builtin___clear_cache((char*)stub,(char*)stub+16);
 if(mprotect(stub,4096,PROT_READ|PROT_EXEC))die("return hook RX");
 void *page=(void*)((uintptr_t)call&~4095ULL);
 if(mprotect(page,4096,PROT_READ|PROT_WRITE|PROT_EXEC))die("return call writable");
 *call=0x94000000u|((uint32_t)(delta/4)&0x03ffffffu);
 __builtin___clear_cache((char*)call,(char*)call+4);
 if(mprotect(page,4096,PROT_READ|PROT_EXEC))die("return call RX");
 fprintf(logfile,"return_hook,guarded_call=2052c,original=25cd0,publish_after_native_return=1\n");
}

static void wrapped(void *self,void *cb,void *result){int old=eye;eye=*(int*)((char*)self+0x20);if(eye<0||eye>1)die("eye");unsigned count=*(unsigned*)((char*)result+16);unsigned char *buffers=*(unsigned char**)((char*)result+24);
if(count && (!buffers || !*(void**)(buffers+8))){fprintf(logfile,"invalid_buffer,%d,%u,count=%u,status=%d,ts=%llu\n",eye,*(unsigned*)result,count,buffers?*(int*)(buffers+16):-1,(unsigned long long)ns());eye=old;return;}
raw_handle=count?*(void**)(buffers+8):NULL;post(self,cb,result);eye=old;}
static void init(void){
 FILE *(*openfile)(const char*,const char*)=dlsym(RTLD_NEXT,"fopen");logfile=openfile(P "codec.csv","w");if(!logfile)die("log");setvbuf(logfile,NULL,_IOLBF,0);
 test_mode=0; diskinit();input=(void*)1;out=calloc(stripes,sizeof(*out));sizes=calloc(stripes,sizeof(*sizes));if(!input||!out||!sizes)die("alloc");
 for(int n=0;n<stripes;n++){out[n]=malloc(W*height*4+65536);if(!out[n])die("out");}
 scratch_out=out;
 pthread_barrier_init(&begin,NULL,9);pthread_barrier_init(&end,NULL,9);for(int i=0;i<8;i++){pthread_t t;if(pthread_create(&t,0,worker,0))die("thread");}
 void **vt=dlsym(RTLD_DEFAULT,"_ZTV24QCamxHAL3TestPreviewOnly");post=dlsym(RTLD_DEFAULT,"_ZN24QCamxHAL3TestPreviewOnly18CapturePostProcessEP14DeviceCallbackP22camera3_capture_result");if(!vt||!post||vt[2]!=(void*)post)die("vtable identity");if(mprotect((void*)((uintptr_t)vt&~4095ULL),4096,PROT_READ|PROT_WRITE))die("mprotect");vt[2]=wrapped;install_release_hook();
 fprintf(logfile,"ready,W=%d,H=%d,source_stride=%d,source_width=4608,encoded_width=4608,workers=8,request_cap=15,quant=Q84max1\n",SW,H,SS);
}
FILE *fopen(const char *path,const char *mode){static FILE *(*orig)(const char*,const char*);if(!orig)orig=dlsym(RTLD_NEXT,"fopen");if(strncmp(path,"/data/misc/camera/",18)||mode[0]!='w')return orig(path,mode);id=-1;sscanf(strrchr(path,'/')+1,"preview_w[%*d]_h[%*d]_id[%d]",&id);sink=orig("/dev/null",mode);length=0;return sink;}
size_t fwrite(const void *buf,size_t size,size_t count,FILE*f){static size_t(*orig)(const void*,size_t,size_t,FILE*);if(!orig)orig=dlsym(RTLD_NEXT,"fwrite");if(!sink||f!=sink)return orig(buf,size,count,f);size_t bytes=size*count;if(length==0&&bytes>=(size_t)SS*H&&access(P "codec-go",F_OK)==0&&access(P "codec-stop",F_OK)!=0){
 if(eye<0||id<0)die("frame identity");uint64_t arrived=ns();int pending=atomic_fetch_add(&waiting,1)+1;pthread_mutex_lock(&lock);if(pending>maxwaiting)maxwaiting=pending;uint64_t start=ns();
 if(pending_release.valid)die("unreturned previous RAW");
 struct slot *reserved=reserve_frame(eye,id);
 out=reserved?reserved->stripe:scratch_out;
 input=(uint8_t*)buf;
 uint64_t copied=ns();atomic_store(&next,0);pthread_barrier_wait(&begin);pthread_barrier_wait(&end);uint64_t done=ns();size_t total=0;for(int n=0;n<stripes;n++)total+=sizes[n]+4;
 prepare_frame(reserved,eye,id,arrived,done,total);
 pending_release.valid=1;pending_release.e=eye;pending_release.req=id;pending_release.handle=raw_handle;pending_release.s=reserved;frames[eye]++;uint64_t finish=ns();fprintf(logfile,"frame,%d,%d,%llu,%llu,%llu,%llu,%llu,%zu,%d\n",eye,id,(unsigned long long)arrived,(unsigned long long)start,(unsigned long long)copied,(unsigned long long)done,(unsigned long long)finish,total,pending);atomic_fetch_sub(&waiting,1);pthread_mutex_unlock(&lock);
 }length+=bytes;return count;}
int fclose(FILE*f){static int(*orig)(FILE*);if(!orig)orig=dlsym(RTLD_NEXT,"fclose");if(f==sink)sink=NULL;return orig(f);}
static void finish(void){if(!logfile)return;diskfinish();fprintf(logfile,"summary,%u,%u,maxwaiting=%d\n",frames[0],frames[1],maxwaiting);fflush(logfile);}
void exit(int status){finish();fflush(NULL);_exit(status);}
typedef int(*mainfn)(int,char**,char**);static mainfn actual_main;
static int run_main(int argc,char**argv,char**envp){if(!strstr(argv[0],"camx-hal3-test"))return actual_main(argc,argv,envp);init();int r=actual_main(argc,argv,envp);exit(r);}
int __libc_start_main(mainfn m,int argc,char**argv,void*initfn,void*fini,void*rtld,void*sp){typedef int(*fn)(mainfn,int,char**,void*,void*,void*,void*);actual_main=m;return((fn)dlsym(RTLD_NEXT,"__libc_start_main"))(run_main,argc,argv,initfn,fini,rtld,sp);}
