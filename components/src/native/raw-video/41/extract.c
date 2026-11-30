#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <arm_neon.h>
#define W 4928
static int height=308;
static void die(const char*s){fprintf(stderr,"%s\n",s);exit(1);}
static inline uint16x8_t read8(const uint8_t*raw){const uint8x8_t hi={0,1,2,3,5,6,7,8},lo={4,4,4,4,9,9,9,9};const int8x8_t shift={0,-2,-4,-6,0,-2,-4,-6};uint16_t t;memcpy(&t,raw+8,2);uint8x16_t b=vcombine_u8(vld1_u8(raw),vcreate_u8(t));return vorrq_u16(vshll_n_u8(vqtbl1_u8(b,hi),2),vmovl_u8(vand_u8(vshl_u8(vqtbl1_u8(b,lo),shift),vdup_n_u8(3))));}
#include "levels.h"
#include "fast3.h"
#include "tail.h"
struct Header{char magic[8];uint32_t bytes,request,w,h,parts,shift;uint64_t exposure[2];uint32_t sizes[48];};
int main(int argc,char**argv){if(argc!=3)return 2;FILE*f=fopen(argv[1],"rb");if(!f)die("input");unsigned char hdr[4096];if(fread(hdr,1,4096,f)!=4096)die("header");struct Header*h=(struct Header*)hdr;
 if(memcmp(h->magic,"X6D4B01",8)||h->w!=4912||h->h!=4912||h->parts!=16||h->shift||h->bytes!=4096)die("schema");
 size_t pixels=(size_t)W*height;uint16_t *raw=malloc(pixels*2);uint8_t*b=malloc(pixels*4+65536);
 for(int eye=0;eye<2;eye++){char name[1000];snprintf(name,sizeof(name),"%s-CAM%d.u16",argv[2],eye);FILE*out=fopen(name,"wb");if(!out)die("output");
  for(int stripe=0;stripe<16;stripe++){unsigned n=h->sizes[eye*16+stripe];size_t aligned=(n+4095)&~4095;if(n<4||aligned>pixels*4+65536||fread(b,1,aligned,f)!=aligned)die("block");uint32_t len;memcpy(&len,b,4);if(len+4>n)die("length");unpack_rice(b+4,len,raw);
   uint8_t*low=malloc(pixels/2);read_tails(b+4+len,n-4-len,low,pixels);for(size_t i=0;i<pixels;i++)raw[i]=levels[raw[i]]+((low[i/2]>>(4*(i&1)))&15);free(low);for(int y=0;y<height && stripe*height+y<4912;y++)if(fwrite(raw+y*W,2,4912,out)!=4912)die("write");
  }if(fclose(out))die("close");
 }if(fgetc(f)!=EOF)die("trailing data");printf("decoded pair request=%u, %u x %u, 14-bit exact code values\n",h->request,h->w,h->h);return 0;}
