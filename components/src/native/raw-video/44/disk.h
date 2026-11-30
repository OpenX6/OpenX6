#include <fcntl.h>
#include <errno.h>
#include <sys/stat.h>
#include <sys/vfs.h>
#include <arm_acle.h>
#define QCAP 32
#define SLOT_CAP (56u*1024*1024)
static struct slot {uint8_t *data;size_t len;uint32_t eye,id,seq;uint64_t enqueue;} slots[QCAP];
static pthread_mutex_t qlock=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t qcond=PTHREAD_COND_INITIALIZER;
static int clockfd=-1;
static uint64_t qhead,qtail,queuedbytes,peakbytes,totalwritten;
static unsigned qpeak,queuedframes[2],writtenframes[2],dropped[2];
static int stopping,diskfd,dirfd;static _Atomic int iofailed;static pthread_t diskthread;static FILE *disklog;
static void u32(uint8_t*p,uint32_t v){memcpy(p,&v,4);}static void u64(uint8_t*p,uint64_t v){memcpy(p,&v,8);}
static uint32_t crc32c(const uint8_t*p,size_t n){uint32_t c=~0u;while(n>=8){uint64_t v;memcpy(&v,p,8);c=__crc32cd(c,v);p+=8;n-=8;}while(n--)c=__crc32cb(c,*p++);return ~c;}
static uint32_t pixel_crc_update(uint32_t c,const uint8_t*p,size_t n){while(n>=8){uint64_t v;memcpy(&v,p,8);c=__crc32cd(c,v);p+=8;n-=8;}while(n--)c=__crc32cb(c,*p++);return c;}
static void *diskwriter(void *unused){
 for(;;){pthread_mutex_lock(&qlock);while(qtail==qhead&&!stopping)pthread_cond_wait(&qcond,&qlock);if(qtail==qhead){pthread_mutex_unlock(&qlock);break;}struct slot *s=&slots[qtail%QCAP];pthread_mutex_unlock(&qlock);
  uint64_t begin=ns();size_t off=0;
  while(off<s->len){ssize_t n=pwrite(diskfd,s->data+off,s->len-off,(off_t)(totalwritten+off));if(n<0&&errno==EINTR)continue;if(n<=0||n%4096){iofailed=1;fprintf(disklog,"io_error,%d,%zd\n",errno,n);break;}off+=n;}
  uint64_t done=ns();pthread_mutex_lock(&qlock);
  fprintf(disklog,"write,%u,%u,%u,%llu,%zu,%llu,%llu,%llu,%llu,%llu\n",s->seq,s->eye,s->id,(unsigned long long)totalwritten,s->len,(unsigned long long)s->enqueue,(unsigned long long)begin,(unsigned long long)done,(unsigned long long)(qhead-qtail),(unsigned long long)queuedbytes);
  if(!iofailed){writtenframes[s->eye]++;totalwritten+=s->len;}
  queuedbytes-=s->len;qtail++;pthread_cond_broadcast(&qcond);pthread_mutex_unlock(&qlock);if(iofailed)break;
 }
 return 0;
}
static void diskinit(void){
 char target[512];FILE*f=fopen(P "target.txt","r");if(!f||!fgets(target,sizeof(target),f))die("target");fclose(f);target[strcspn(target,"\r\n")]=0;
 if(strncmp(target,"/mnt/quickreader/RAWVIDEO-",strlen("/mnt/quickreader/RAWVIDEO-")))die("target scope");
 const char *device=getenv("CARD_DEVICE");if(!device||strncmp(device,"/dev/",5))die("device scope");
 dirfd=open(target,O_DIRECTORY|O_RDONLY|O_NOFOLLOW|O_CLOEXEC);struct stat st,dev;struct statfs fs;
 if(dirfd<0||fstat(dirfd,&st)||stat(device,&dev)||!S_ISBLK(dev.st_mode)||st.st_dev!=dev.st_rdev||fstatfs(dirfd,&fs)||fs.f_type!=0x2011BAB0||(double)fs.f_bavail*fs.f_bsize<2e9)die("external storage guard");
 diskfd=openat(dirfd,"capture.x6b",O_EXCL|O_CREAT|O_RDWR|O_DIRECT|O_CLOEXEC|O_NOFOLLOW,0600);if(diskfd<0)die("exclusive capture file");
 clockfd=open(P "clockmap",O_RDONLY|O_CLOEXEC);if(clockfd<0)die("clockmap");
 disklog=fopen(P "disk.csv","w");if(!disklog)die("disk log");setvbuf(disklog,0,_IOLBF,0);
 for(int i=0;i<QCAP;i++)if(posix_memalign((void**)&slots[i].data,4096,SLOT_CAP))die("write queue allocation");
 if(pthread_create(&diskthread,0,diskwriter,0))die("writer thread");
}
static void enqueue_frame(int e,int req,uint64_t arrived,uint64_t coded,size_t payload){
 pthread_mutex_lock(&qlock);uint64_t depth=qhead-qtail;
 if(iofailed||depth>=QCAP){dropped[e]++;fprintf(disklog,"queue_drop,%d,%d,%llu,%llu\n",e,req,(unsigned long long)ns(),(unsigned long long)depth);pthread_mutex_unlock(&qlock);return;}
 struct slot*s=&slots[qhead%QCAP];pthread_mutex_unlock(&qlock);
 uint64_t stamp[4];off_t co=(off_t)(e*16384+(req+1)%16384)*32;
 int valid=0;for(int attempt=0;attempt<21;attempt++){if(pread(clockfd,stamp,sizeof(stamp),co)==sizeof(stamp)&&stamp[0]==(uint64_t)req+1&&stamp[1]&&stamp[2]&&stamp[3]){valid=1;break;}usleep(250);}
 if(!valid||stamp[0]!=(uint64_t)req+1||!stamp[1]||!stamp[2]||!stamp[3]){fprintf(disklog,"clock_missing,%d,%d\n",e,req);return;}
 size_t bytes=(4096+payload+4095)&~4095ULL;if(bytes>SLOT_CAP)die("slot capacity");uint8_t*p=s->data;memset(p,0,4096);memcpy(p,"X6F5Q02",8);
 u32(p+8,2);u32(p+12,bytes);u32(p+16,payload);u32(p+20,e);u32(p+24,req);u32(p+28,qhead);u32(p+32,5760);u32(p+36,5760);u32(p+40,5760);u32(p+44,stripes);u32(p+48,2);u32(p+52,84);u32(p+56,896);u32(p+80,0);u32(p+84,0);u32(p+88,83);u64(p+64,arrived);u64(p+72,coded);
 u64(p+96,stamp[1]);u64(p+104,stamp[2]);u64(p+112,stamp[3]);
 size_t at=4096;for(int n=0;n<stripes;n++){u32(p+128+n*4,sizes[n]);u32(p+at,sizes[n]);at+=4;memcpy(p+at,out[n],sizes[n]);at+=sizes[n];}if(at!=4096+payload)die("payload count");u32(p+60,crc32c(p+4096,payload));memset(p+at,0,bytes-at);
 fprintf(disklog,"stamp,%d,%d,%llu,%llu,%llu\n",e,req,(unsigned long long)stamp[1],(unsigned long long)stamp[2],(unsigned long long)stamp[3]);
 s->eye=e;s->id=req;s->seq=qhead;s->len=bytes;s->enqueue=ns();pthread_mutex_lock(&qlock);qhead++;queuedframes[e]++;queuedbytes+=bytes;depth=qhead-qtail;if(depth>qpeak)qpeak=depth;if(queuedbytes>peakbytes)peakbytes=queuedbytes;fprintf(disklog,"enqueue,%u,%u,%u,%llu,%zu,%llu,%llu\n",s->seq,s->eye,s->id,(unsigned long long)s->enqueue,s->len,(unsigned long long)depth,(unsigned long long)queuedbytes);pthread_cond_signal(&qcond);pthread_mutex_unlock(&qlock);
}
static void diskfinish(void){if(!disklog)return;uint64_t begin=ns();pthread_mutex_lock(&qlock);stopping=1;pthread_cond_signal(&qcond);pthread_mutex_unlock(&qlock);pthread_join(diskthread,0);uint64_t drain=ns();if(fdatasync(diskfd))die("disk flush");uint64_t synced=ns();if(close(diskfd)||fsync(dirfd)||close(dirfd))die("disk close");fprintf(disklog,"disk_summary,queued=%u/%u,written=%u/%u,dropped=%u/%u,peak_frames=%u,peak_bytes=%llu,total_bytes=%llu,drain_ms=%.6f,flush_ms=%.6f,iofailed=%d\n",queuedframes[0],queuedframes[1],writtenframes[0],writtenframes[1],dropped[0],dropped[1],qpeak,(unsigned long long)peakbytes,(unsigned long long)totalwritten,(drain-begin)/1e6,(synced-drain)/1e6,iofailed);fflush(disklog);if(iofailed)die("disk writer failure");}
