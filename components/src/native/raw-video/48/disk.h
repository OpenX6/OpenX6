#include <fcntl.h>
#include <errno.h>
#include <sys/stat.h>
#ifdef HOST_TEST
#include <sys/mount.h>
#ifndef O_DIRECT
#define O_DIRECT 0
#endif
#else
#include <sys/vfs.h>
#endif
#ifndef HOST_TEST
#include <arm_acle.h>
#endif
#define QCAP 32
#define SLOT_CAP (32u*1024*1024)
#define STRIPE_CAP ((size_t)W*height*2+65536)
// One bounded pool across reserved/packing/writing: never more than32 eye frames.
// State1 belongs to compressor; state2 owns no RAW memory; state3 belongs to writer.
static struct slot {uint8_t *data,**stripe;size_t *sizes,len,payload;uint32_t eye,id,seq;uint64_t arrived,coded,enqueue,released,stamp[3];int state;} slots[QCAP];
static pthread_mutex_t qlock=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t qcond=PTHREAD_COND_INITIALIZER;
static uint64_t qhead,qpack,qtail,queuedbytes,peakbytes,totalwritten;
static unsigned qpeak,queuedframes[2],writtenframes[2],dropped[2];
static int clockfd=-1;
static int stopping,diskfd=-1,dirfd=-1;static _Atomic int iofailed;static pthread_t diskthread,packthread;static FILE *disklog;
static void u32(uint8_t*p,uint32_t v){memcpy(p,&v,4);}static void u64(uint8_t*p,uint64_t v){memcpy(p,&v,8);}
static uint32_t crc32c(const uint8_t*p,size_t n){uint32_t c=~0u;
#ifdef HOST_TEST
 while(n--){c^=*p++;for(int b=0;b<8;b++)c=(c>>1)^((0u-(c&1))&0x82f63b78u);}
#else
 while(n>=8){uint64_t v;memcpy(&v,p,8);c=__crc32cd(c,v);p+=8;n-=8;}while(n--)c=__crc32cb(c,*p++);
#endif
 return ~c;}
static void *packer(void *unused){
 for(;;){pthread_mutex_lock(&qlock);
  while((qpack==qhead||slots[qpack%QCAP].state!=2)&&!iofailed){if(stopping&&qpack==qhead)break;pthread_cond_wait(&qcond,&qlock);}
  if(iofailed||(stopping&&qpack==qhead)){pthread_mutex_unlock(&qlock);break;}
  struct slot*s=&slots[qpack%QCAP];if(s->state!=2||!s->released)die("pack before RAW return");pthread_mutex_unlock(&qlock);
  uint64_t stamp[4],checkreq=0;off_t co=(off_t)(s->eye*16384+(s->id+1)%16384)*32;int valid=0;
  for(int attempt=0;attempt<21;attempt++){
   if(pread(clockfd,stamp,sizeof(stamp),co)==sizeof(stamp)&&pread(clockfd,&checkreq,8,co)==8&&stamp[0]==(uint64_t)s->id+1&&checkreq==stamp[0]&&stamp[1]&&stamp[2]&&stamp[3]){valid=1;break;}
   usleep(250);
  }
  if(!valid)die("exposure stamp unavailable");memcpy(s->stamp,stamp+1,sizeof(s->stamp));
  fprintf(disklog,"stamp,%u,%u,%llu,%llu,%llu\n",s->eye,s->id,(unsigned long long)s->stamp[0],(unsigned long long)s->stamp[1],(unsigned long long)s->stamp[2]);
  uint64_t start=ns();uint8_t*p=s->data;memset(p,0,4096);memcpy(p,"X6C9Q02",8);
  u32(p+8,2);u32(p+12,s->len);u32(p+16,s->payload);u32(p+20,s->eye);u32(p+24,s->id);u32(p+28,s->seq);u32(p+32,SW);u32(p+36,H);u32(p+40,W);u32(p+44,stripes);u32(p+48,2);u32(p+52,84);u32(p+56,896);u64(p+64,s->arrived);u64(p+72,s->coded);
  u32(p+80,0);u32(p+84,0);u32(p+88,36);u64(p+96,s->stamp[0]);u64(p+104,s->stamp[1]);u64(p+112,s->stamp[2]);
  size_t at=4096;for(int n=0;n<stripes;n++){u32(p+128+n*4,s->sizes[n]);u32(p+at,s->sizes[n]);at+=4;memcpy(p+at,s->stripe[n],s->sizes[n]);at+=s->sizes[n];}
  if(at!=4096+s->payload)die("payload count");uint64_t copied=ns();u32(p+60,crc32c(p+4096,s->payload));uint64_t crc_done=ns();memset(p+at,0,s->len-at);
  pthread_mutex_lock(&qlock);s->state=3;qpack++;
  fprintf(disklog,"pack,%u,%u,%llu,%llu,%llu,%llu,%llu\n",s->eye,s->id,(unsigned long long)s->released,(unsigned long long)start,(unsigned long long)copied,(unsigned long long)crc_done,(unsigned long long)ns());
  pthread_cond_broadcast(&qcond);pthread_mutex_unlock(&qlock);
 }
 return 0;
}
static void *diskwriter(void *unused){
 for(;;){pthread_mutex_lock(&qlock);
  while((qtail==qhead||slots[qtail%QCAP].state!=3)&&!iofailed){if(stopping&&qtail==qhead)break;pthread_cond_wait(&qcond,&qlock);}
  if(iofailed||(stopping&&qtail==qhead)){pthread_mutex_unlock(&qlock);break;}
  struct slot*s=&slots[qtail%QCAP];if(s->state!=3)die("write before pack");pthread_mutex_unlock(&qlock);
  uint64_t begin=ns();size_t off=0;
#ifdef HOST_TEST
  struct timespec delay={0,1000000};nanosleep(&delay,NULL);
  if(memcmp(s->data,"X6C9Q02",8)||crc32c(s->data+4096,s->payload)!=*(uint32_t*)(s->data+60))die("host record crc");
  for(int n=0;n<stripes;n++)for(size_t j=0;j<s->sizes[n];j++)if(s->stripe[n][j]!=(uint8_t)(s->id+n+j))die("overwritten output slot");
  size_t check_at=4096;for(int n=0;n<stripes;n++){if(memcmp(s->data+check_at,&(uint32_t){s->sizes[n]},4))die("packed stripe size");check_at+=4;for(size_t j=0;j<s->sizes[n];j++)if(s->data[check_at+j]!=(uint8_t)(s->id+n+j))die("packed identity");check_at+=s->sizes[n];}
#endif
  while(!test_mode&&off<s->len){ssize_t n=pwrite(diskfd,s->data+off,s->len-off,(off_t)(totalwritten+off));if(n<0&&errno==EINTR)continue;if(n<=0||n%4096){iofailed=1;fprintf(disklog,"io_error,%d,%zd\n",errno,n);break;}off+=n;}
  uint64_t done=ns();pthread_mutex_lock(&qlock);
  fprintf(disklog,"write,%u,%u,%u,%llu,%zu,%llu,%llu,%llu,%llu,%llu\n",s->seq,s->eye,s->id,(unsigned long long)totalwritten,s->len,(unsigned long long)s->enqueue,(unsigned long long)begin,(unsigned long long)done,(unsigned long long)(qhead-qtail),(unsigned long long)queuedbytes);
  if(!iofailed){writtenframes[s->eye]++;totalwritten+=s->len;}
  queuedbytes-=s->len;s->state=0;qtail++;pthread_cond_broadcast(&qcond);pthread_mutex_unlock(&qlock);if(iofailed)break;
 }
 return 0;
}
static void diskinit(void){
 if(test_mode)goto allocate;
 char target[512];FILE*f=fopen(P "target.txt","r");if(!f||!fgets(target,sizeof(target),f))die("target");fclose(f);target[strcspn(target,"\r\n")]=0;
 if(strncmp(target,"/mnt/quickreader/RAWVIDEO-",25))die("target scope");
 const char *device=getenv("CARD_DEVICE");if(!device||strncmp(device,"/dev/",5))die("device scope");
 dirfd=open(target,O_DIRECTORY|O_RDONLY|O_NOFOLLOW|O_CLOEXEC);struct stat st,dev;struct statfs fs;
 if(dirfd<0||fstat(dirfd,&st)||stat(device,&dev)||!S_ISBLK(dev.st_mode)||st.st_dev!=dev.st_rdev||fstatfs(dirfd,&fs)||fs.f_type!=0x2011BAB0||(double)fs.f_bavail*fs.f_bsize<2e9)die("external storage guard");
 diskfd=openat(dirfd,"capture.x6b",O_EXCL|O_CREAT|O_RDWR|O_DIRECT|O_CLOEXEC|O_NOFOLLOW,0600);if(diskfd<0)die("exclusive capture file");
 allocate:;
 clockfd=open(P "clockmap",O_RDONLY|O_CLOEXEC);if(clockfd<0)die("clockmap");
 disklog=fopen(P "disk.csv","w");if(!disklog)die("disk log");setvbuf(disklog,0,_IOLBF,0);
 for(int i=0;i<QCAP;i++){
  struct slot*s=&slots[i];if(posix_memalign((void**)&s->data,4096,SLOT_CAP))die("write queue allocation");
  s->stripe=calloc(stripes,sizeof(void*));s->sizes=calloc(stripes,sizeof(size_t));uint8_t*encoded;
  if(!s->stripe||!s->sizes||posix_memalign((void**)&encoded,64,STRIPE_CAP*stripes))die("independent compressed slot");
  for(int n=0;n<stripes;n++)s->stripe[n]=encoded+n*STRIPE_CAP;
 }
 if(pthread_create(&packthread,0,packer,0)||pthread_create(&diskthread,0,diskwriter,0))die("consumer threads");
}
static struct slot*reserve_frame(int e,int req){
 pthread_mutex_lock(&qlock);uint64_t depth=qhead-qtail;
 if(iofailed||depth>=QCAP){dropped[e]++;fprintf(disklog,"queue_drop,%d,%d,%llu,%llu\n",e,req,(unsigned long long)ns(),(unsigned long long)depth);pthread_mutex_unlock(&qlock);return NULL;}
 struct slot*s=&slots[qhead%QCAP];if(s->state)die("reserved occupied slot");s->state=1;s->seq=qhead++;s->released=0;s->eye=e;s->id=req;
 if(qhead-qtail>qpeak)qpeak=qhead-qtail;pthread_mutex_unlock(&qlock);return s;
}
static void prepare_frame(struct slot*s,int e,int req,uint64_t arrived,uint64_t coded,size_t payload){
 if(!s)return;if(s->state!=1||s->eye!=e||s->id!=req)die("compressed identity");
 s->payload=payload;s->len=(4096+payload+4095)&~4095ULL;if(s->len>SLOT_CAP)die("slot capacity");
 for(int n=0;n<stripes;n++){if(sizes[n]>STRIPE_CAP)die("stripe bound");s->sizes[n]=sizes[n];}
 s->arrived=arrived;s->coded=coded;
}
static void publish_released(struct slot*s,int e,int req,uint64_t released){
 pthread_mutex_lock(&qlock);
 fprintf(disklog,"released,%d,%d,%llu\n",e,req,(unsigned long long)released);
 if(s){
  if(s->state!=1||s->eye!=e||s->id!=req)die("release identity");s->released=released;s->enqueue=ns();s->state=2;queuedframes[e]++;queuedbytes+=s->len;if(queuedbytes>peakbytes)peakbytes=queuedbytes;
  fprintf(disklog,"enqueue,%u,%u,%u,%llu,%zu,%llu,%llu\n",s->seq,s->eye,s->id,(unsigned long long)s->enqueue,s->len,(unsigned long long)(qhead-qtail),(unsigned long long)queuedbytes);pthread_cond_broadcast(&qcond);
 }
 pthread_mutex_unlock(&qlock);
}
static void diskfinish(void){
 if(!disklog)return;uint64_t begin=ns();pthread_mutex_lock(&qlock);stopping=1;pthread_cond_broadcast(&qcond);pthread_mutex_unlock(&qlock);
 pthread_join(packthread,0);pthread_join(diskthread,0);uint64_t drain=ns();
 if(!test_mode&&fdatasync(diskfd))die("disk flush");uint64_t synced=ns();if(!test_mode&&(close(diskfd)||fsync(dirfd)||close(dirfd)))die("disk close");
 if(qhead!=qtail||qhead!=qpack)die("unreleased compressed slots");
 fprintf(disklog,"disk_summary,queued=%u/%u,written=%u/%u,dropped=%u/%u,peak_frames=%u,peak_bytes=%llu,total_bytes=%llu,drain_ms=%.6f,flush_ms=%.6f,iofailed=%d\n",queuedframes[0],queuedframes[1],writtenframes[0],writtenframes[1],dropped[0],dropped[1],qpeak,(unsigned long long)peakbytes,(unsigned long long)totalwritten,(drain-begin)/1e6,(synced-drain)/1e6,iofailed);
 fflush(disklog);if(iofailed)die("disk writer failure");
}
