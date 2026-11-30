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
#include <math.h>
#define IMAGE_SIZE 6000
#include <unistd.h>
#include <sys/mman.h>
#define P "./"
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

#define MASK_RADIUS 3060
#define MASK_ROWS 6016
#define MASK_STRIDE 752
#include "circle.h"
static unsigned char coverage[2][6016][752];
static uint16x8_t lanes[256];
static int frame_eye;
static void load_tables(void){
 for(int b=0;b<256;b++){uint16_t p[8];for(int j=0;j<8;j++)p[j]=(b>>j&1)?65535:0;lanes[b]=vld1q_u16(p);}
 for(unsigned e=0;e<2;e++) calibrated_circle(coverage[e],e);
}
static inline uint16x8_t maskread(const uint8_t *p,unsigned m){
 if(m==255)return read8(p);
 if(!m)return vdupq_n_u16(64);
 return vbslq_u16(lanes[m],read8(p),vdupq_n_u16(64));
}

#include "maskcodec.h"

#include "disk.h"
static void write_cover(const uint8_t *src){
 unsigned char rgb[176*120*3]={0},lut[1024];
 for(int k=0;k<1024;k++)lut[k]=k<=64?0:(unsigned char)(255*pow((k-64)/959.0,0.45)+0.5);
 for(int y=0;y<120;y++)for(int x=0;x<120;x++){
   unsigned yy=((IMAGE_SIZE*y/120+IMAGE_SIZE/240)/2)*2, xx=((IMAGE_SIZE*x/120+IMAGE_SIZE/240)/4)*4;
   const uint8_t *top=src+(size_t)yy*(W*5/4)+xx/4*5,*bot=top+(W*5/4);
   unsigned a=4*top[0]+(top[4]&3),b=4*top[1]+((top[4]>>2)&3);
   unsigned c=4*bot[0]+(bot[4]&3),d=4*bot[1]+((bot[4]>>2)&3);
   unsigned char *out=rgb+3*(y*176+x+28);
   out[0]=lut[c];out[1]=lut[(a+d)/2];out[2]=lut[b];
 }
 int f=openat(dirfd,"cover.rgb",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);
 if(f<0||write(f,rgb,sizeof(rgb))!=sizeof(rgb)||close(f))die("cover");
}

static int first_ids[2];
static uint8_t *laststripe;
static void *worker(void *unused){uint16_t *hist=malloc(W*4);if(!hist)die("hist");for(;;){pthread_barrier_wait(&begin);int n;while((n=atomic_fetch_add(&next,1))<stripes){unsigned tails=0;uint64_t a=0,b=0;sizes[n]=pack_variant(&coverage[frame_eye][n*height][0],n==stripes-1?laststripe:input+(size_t)n*height*W*5/4,out[n],hist,&tails,&a,&b);}pthread_barrier_wait(&end);}return 0;}
static __thread int eye=-1,id=-1;static __thread FILE *sink;static __thread size_t length;
static void (*post)(void*,void*,void*);
static void wrapped(void *self,void *cb,void *result){int old=eye;eye=*(int*)((char*)self+0x20);if(eye<0||eye>1)die("eye");unsigned count=*(unsigned*)((char*)result+16);unsigned char *buffers=*(unsigned char**)((char*)result+24);
if(count && (!buffers || !*(void**)(buffers+8))){fprintf(logfile,"invalid_buffer,%d,%u,count=%u,status=%d,ts=%llu\n",eye,*(unsigned*)result,count,buffers?*(int*)(buffers+16):-1,(unsigned long long)ns());eye=old;return;}
post(self,cb,result);eye=old;}
static void init(void){
 FILE *(*openfile)(const char*,const char*)=dlsym(RTLD_NEXT,"fopen");logfile=openfile(P "codec.csv","w");if(!logfile)die("log");setvbuf(logfile,NULL,_IOLBF,0);
 load_tables();diskinit();setup_lut();laststripe=calloc((size_t)W*height*5/4+32,1);input=laststripe;out=calloc(stripes,sizeof(*out));sizes=calloc(stripes,sizeof(*sizes));if(!input||!out||!sizes)die("alloc");
 for(int n=0;n<stripes;n++){out[n]=malloc(W*height*4+65536);if(!out[n])die("out");}
 pthread_barrier_init(&begin,NULL,9);pthread_barrier_init(&end,NULL,9);for(int i=0;i<8;i++){pthread_t t;if(pthread_create(&t,0,worker,0))die("thread");}
 void **vt=dlsym(RTLD_DEFAULT,"_ZTV24QCamxHAL3TestPreviewOnly");post=dlsym(RTLD_DEFAULT,"_ZN24QCamxHAL3TestPreviewOnly18CapturePostProcessEP14DeviceCallbackP22camera3_capture_result");if(!vt||!post||vt[2]!=(void*)post)die("vtable identity");if(mprotect((void*)((uintptr_t)vt&~4095ULL),4096,PROT_READ|PROT_WRITE))die("mprotect");vt[2]=wrapped;
 fprintf(logfile,"ready,W=%d,H=%d,source_stride=7520,workers=8,request_cap=12,predictor=avg,entropy=block16,quant=step2,exact=0-84+896-1023\n",W,H);
}
FILE *fopen(const char *path,const char *mode){static FILE *(*orig)(const char*,const char*);if(!orig)orig=dlsym(RTLD_NEXT,"fopen");if(strncmp(path,"/data/misc/camera/",18)||mode[0]!='w')return orig(path,mode);id=-1;sscanf(strrchr(path,'/')+1,"preview_w[%*d]_h[%*d]_id[%d]",&id);sink=orig("/dev/null",mode);length=0;return sink;}
size_t fwrite(const void *buf,size_t size,size_t count,FILE*f){static size_t(*orig)(const void*,size_t,size_t,FILE*);if(!orig)orig=dlsym(RTLD_NEXT,"fwrite");if(!sink||f!=sink)return orig(buf,size,count,f);size_t bytes=size*count;if(length==0&&bytes>=45120000&&access(P "codec-go",F_OK)==0&&access(P "codec-stop",F_OK)!=0){
 if(eye<0||id<0)die("frame identity");uint64_t arrived=ns();int pending=atomic_fetch_add(&waiting,1)+1;pthread_mutex_lock(&lock);if(pending>maxwaiting)maxwaiting=pending;uint64_t start=ns();
 frame_eye=eye;input=(uint8_t*)buf;memcpy(laststripe,(const uint8_t*)buf+(size_t)5984*7520,(size_t)16*7520);
 uint64_t copied=ns();atomic_store(&next,0);pthread_barrier_wait(&begin);pthread_barrier_wait(&end);uint64_t done=ns();size_t total=0;for(int n=0;n<stripes;n++)total+=sizes[n]+4;
 if(!frames[0]&&!frames[1])write_cover(input);
 enqueue_frame(eye,id,arrived,done,total);frames[eye]++;uint64_t finish=ns();fprintf(logfile,"frame,%d,%d,%llu,%llu,%llu,%llu,%llu,%zu,%d\n",eye,id,(unsigned long long)arrived,(unsigned long long)start,(unsigned long long)copied,(unsigned long long)done,(unsigned long long)finish,total,pending);atomic_fetch_sub(&waiting,1);pthread_mutex_unlock(&lock);
 }length+=bytes;return count;}
int fclose(FILE*f){static int(*orig)(FILE*);if(!orig)orig=dlsym(RTLD_NEXT,"fclose");if(f==sink)sink=NULL;return orig(f);}
static void finish(void){if(!logfile)return;diskfinish();fprintf(logfile,"summary,%u,%u,maxwaiting=%d\n",frames[0],frames[1],maxwaiting);fflush(logfile);}
void exit(int status){finish();fflush(NULL);_exit(status);}
typedef int(*mainfn)(int,char**,char**);static mainfn actual_main;
static int run_main(int argc,char**argv,char**envp){if(!strstr(argv[0],"camx-hal3-test"))return actual_main(argc,argv,envp);init();int r=actual_main(argc,argv,envp);exit(r);}
int __libc_start_main(mainfn m,int argc,char**argv,void*initfn,void*fini,void*rtld,void*sp){typedef int(*fn)(mainfn,int,char**,void*,void*,void*,void*);actual_main=m;return((fn)dlsym(RTLD_NEXT,"__libc_start_main"))(run_main,argc,argv,initfn,fini,rtld,sp);}
