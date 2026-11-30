typedef struct {ino_t inode;int fd;unsigned char *map;unsigned refs;uint64_t age;} Mapping;
enum { MAP_CAP=16 };
static Mapping maps[MAP_CAP];
static pthread_mutex_t maplock=PTHREAD_MUTEX_INITIALIZER;
static uint64_t mapclock,evicted;
static int mapped;
static Mapping *acquire(int foreign){
 int fd=syscall(438,pidfd,foreign,0);if(fd<0)return NULL;
 struct stat st;if(fstat(fd,&st)){close(fd);return NULL;}
 pthread_mutex_lock(&maplock);
 int n=0;while(n<mapped && maps[n].inode!=st.st_ino)n++;
 if(n==mapped){
  if(mapped==MAP_CAP){
   n=-1;
   for(int j=0;j<mapped;j++)if(!maps[j].refs && (n<0 || maps[j].age<maps[n].age))n=j;
   if(n<0){pthread_mutex_unlock(&maplock);close(fd);return NULL;}
  }
  char path[80],line[160];size_t bytes=0;snprintf(path,sizeof(path),"/proc/self/fdinfo/%d",fd);
  FILE *f=fopen(path,"r");if(f){while(fgets(line,sizeof(line),f))if(sscanf(line,"size: %zu",&bytes)==1)break;fclose(f);}
  if(bytes!=29675520){pthread_mutex_unlock(&maplock);close(fd);return NULL;}
  void *addr=mmap(NULL,RAW,PROT_READ,MAP_SHARED,fd,0);if(addr==MAP_FAILED){pthread_mutex_unlock(&maplock);close(fd);return NULL;}
  if(n<mapped){if(munmap(maps[n].map,RAW))die("map eviction");close(maps[n].fd);evicted++;}else mapped++;
  maps[n]=(Mapping){.inode=st.st_ino,.fd=fd,.map=addr};
  printf("mapcache,%d,%llu,%llu\n",mapped,(unsigned long long)evicted,(unsigned long long)ns());
 }else close(fd);
 maps[n].refs++;maps[n].age=++mapclock;
 pthread_mutex_unlock(&maplock);
 struct dma_buf_sync sync={.flags=DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ};
 if(ioctl(maps[n].fd,DMA_BUF_IOCTL_SYNC,&sync)){release_mapping(maps[n].fd);return NULL;}
 return &maps[n];
}
static void release_mapping(int fd){
 pthread_mutex_lock(&maplock);
 int n=0;while(n<mapped && maps[n].fd!=fd)n++;
 if(n==mapped || !maps[n].refs)die("mapping ownership");
 maps[n].refs--;maps[n].age=++mapclock;
 pthread_mutex_unlock(&maplock);
}
