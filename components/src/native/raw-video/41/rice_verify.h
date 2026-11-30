
static void verify(void){
 unsigned char *header=alloc_hot(4096);uint16_t *decoded=alloc_hot((size_t)height*W*2);off_t offset=0;int checked=0;
 for(;;){ssize_t n=pread(stream_fd,header,4096,offset);if(n==0)break;if(n!=4096)die("verify header");
  struct Header *h=(struct Header*)header;if(memcmp(h->magic,"X6D4B01",8)||h->w!=4912||h->h!=4912||h->parts!=stripes)die("verify schema");
  off_t at=offset+4096;
  for(int k=0;k<sampled;k++)if(samples[k].req==h->request){
   Pair *p=&samples[k];for(int j=0;j<lanes;j++){
    if(h->sizes[j]!=p->len[j]||pread(stream_fd,p->out[j],aligned(p->len[j]),at)!=(ssize_t)aligned(p->len[j]))die("verify data");
    uint32_t bytes;memcpy(&bytes,p->out[j],4);if(bytes+4>p->len[j])die("verify block");unpack_rice(p->out[j]+4,bytes,decoded);
    uint8_t *low=malloc((size_t)height*W/2);if(!low)die("verify low");size_t tails=p->len[j]-4-bytes;read_tails(p->out[j]+4+bytes,tails,low,(size_t)height*W);
    const uint16_t *raw=(const uint16_t*)p->raw[j/stripes]+(size_t)(j%stripes)*height*W;
    for(size_t a=0;a<(size_t)height*W;a++){if(decoded[a]>=sizeof(levels)/sizeof(*levels))die("index");unsigned v=levels[decoded[a]];if(tails)v+=(low[a/2]>>(4*(a&1)))&15;if(v!=raw[a])die("lossless14 mismatch");}free(low);
    at+=aligned(p->len[j]);
   }
   printf("verified,%d,2,%u,0\n",p->req,W*W);int fd=openat(folder_fd,"verified-request.txt",O_WRONLY|O_CREAT|O_EXCL,0644);if(fd<0)die("verification receipt");dprintf(fd,"%d\n",p->req);if(fsync(fd)||close(fd))die("verification sync");checked++;
  }
  offset+=4096;for(int j=0;j<lanes;j++)offset+=aligned(h->sizes[j]);if(checked==sampled)break;
 }
 if(sampled!=1||checked!=1)die("missing verification sample");
}
