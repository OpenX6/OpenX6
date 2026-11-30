static uint64_t rice_lut[11][2048],pair_lut[11][256];
static void setup_lut(void){for(int k=0;k<11;k++){
 for(int v=0;v<2048;v++){unsigned q=v>>k,n=q+1+k;if(q<=31)rice_lut[k][v]=(((uint64_t)(v&((1u<<k)-1))<<(q+1))|((uint64_t)1<<q))|((uint64_t)n<<56);}
 for(int a=0;a<16;a++)for(int b=0;b<16;b++){uint64_t x=rice_lut[k][a],y=rice_lut[k][b];unsigned n=x>>56,m=y>>56;pair_lut[k][a*16+b]=(x&0x00ffffffffffffffULL)|((y&0x00ffffffffffffffULL)<<n)|((uint64_t)(n+m)<<56);}
}}
// Experimental memory-only codec. Version/parameters external to stripe.
#ifdef FIXED_CODEC
#ifndef FIXED_PREDICTOR
#define FIXED_PREDICTOR 3
#define FIXED_ENTROPY 4
#define FIXED_QSTEP 1
#define FIXED_FLOOR 0
#endif
static const int predictor=FIXED_PREDICTOR,entropy=FIXED_ENTROPY,qstep=FIXED_QSTEP,qfloor=FIXED_FLOOR;
#else
static int predictor=0,entropy=0,qstep=1,qfloor=0;
#endif
static inline uint8_t *p8(uint8_t*p,uint16x8_t z,unsigned b){
 uint64_t t=vget_lane_u64(vreinterpret_u64_u8(vmovn_u16(z)),0),o=0;
 if(b>=8){memcpy(p,&t,8);p+=8;if(b==8)return p;t=vget_lane_u64(vreinterpret_u64_u8(vmovn_u16(vshrq_n_u16(z,8))),0);b-=8;}
 #define L(i) o|=((t>>(8*(i)))&((1u<<b)-1))<<(b*(i));
 L(0)L(1)L(2)L(3)L(4)L(5)L(6)L(7)
 #undef L
 memcpy(p,&o,b);return p+b;
}
static inline uint16x8_t makepred(uint16x8_t l,uint16x8_t u,uint16x8_t ul){
 switch(predictor){case 1:return u;case 2:return l;case 3:{int16x8_t t=vsubq_s16(vaddq_s16(vreinterpretq_s16_u16(l),vreinterpretq_s16_u16(u)),vreinterpretq_s16_u16(ul));return vreinterpretq_u16_s16(vminq_s16(vmaxq_s16(t,vreinterpretq_s16_u16(vminq_u16(l,u))),vreinterpretq_s16_u16(vmaxq_u16(l,u))));}default:return vrhaddq_u16(l,u);}
}
static inline uint16x8_t quant(uint16x8_t v){
 if(qstep==1)return v;
 if(qstep==2){uint16x8_t half=vaddq_u16(vshrq_n_u16(vaddq_u16(vsubq_u16(v,vdupq_n_u16(qfloor)),vdupq_n_u16(1)),1),vdupq_n_u16(qfloor));uint16x8_t result=vbslq_u16(vcgeq_u16(v,vdupq_n_u16(896)),vsubq_u16(v,vdupq_n_u16((896-qfloor)/2)),half);return vbslq_u16(vcleq_u16(v,vdupq_n_u16(qfloor)),v,result);}
 uint32x4_t a=vmull_n_u16(vget_low_u16(vaddq_u16(v,vdupq_n_u16(1))),21846),b=vmull_n_u16(vget_high_u16(vaddq_u16(v,vdupq_n_u16(1))),21846);
 return vcombine_u16(vshrn_n_u32(a,16),vshrn_n_u32(b,16));
}
static size_t pack_variant(const uint8_t*mask,const uint8_t*raw,uint8_t*out,uint16_t*history,unsigned*tails,uint64_t*pt,uint64_t*bt){
 uint8_t*p=out;uint64_t stream=0;unsigned filled=0;memset(history,0,W*4);
 #define EMIT(value,nbits) do {uint64_t vv=(value);unsigned nn=(nbits),old=filled;stream|=vv<<old;filled+=nn;if(filled>=64){memcpy(p,&stream,8);p+=8;filled-=64;stream=old?vv>>(64-old):0;}}while(0)

 for(int y=0;y<height;y++){
  uint16_t*up=history+(y%2)*W;uint16x8_t left=vdupq_n_u16(0),upleft=left;
  for(int x=0;x<W;x+=32){
   uint16x8_t z[4];unsigned widths[4];
   for(int j=0;j<4;j++){
    int c=x+8*j;uint16x8_t v=c>=6000?vdupq_n_u16(0):quant(maskread(raw+((size_t)y*W+c)*5/4,mask[y*752+c/8])),u=vld1q_u16(up+c);
    uint16x8_t pred=makepred(vextq_u16(left,v,6),u,vextq_u16(upleft,u,6));
    left=v;upleft=u;vst1q_u16(up+c,v);int16x8_t d=vreinterpretq_s16_u16(vsubq_u16(v,pred));z[j]=vreinterpretq_u16_s16(veorq_s16(vshlq_n_s16(d,1),vshrq_n_s16(d,15)));
    unsigned t=vmaxvq_u16(z[j]);widths[j]=t?32-__builtin_clz(t):0;
   }
   if(entropy==0){unsigned b0=widths[0]>widths[1]?widths[0]:widths[1],b1=widths[2]>widths[3]?widths[2]:widths[3];*p++=b0|(b1<<4);if(b0==b1)p=pack32(p,z,b0);else{p=pack16(p,z,b0);p=pack16(p,z+2,b1);}}
   else if(entropy==1){*p++=widths[0]|(widths[1]<<4);*p++=widths[2]|(widths[3]<<4);for(int j=0;j<4;j++)p=p8(p,z[j],widths[j]);}
   else {
    uint16_t vals[32];unsigned sum=0,top=0;for(int j=0;j<4;j++){vst1q_u16(vals+8*j,z[j]);sum+=vaddvq_u16(z[j]);if(widths[j]>top)top=widths[j];}
    unsigned mean=sum/32,k0=mean?31-__builtin_clz(mean):0;unsigned best=~0u,kbest=0;
    for(unsigned k=(k0?k0-1:0);k<=k0+1&&k<=10;k++){
     if(top>k+5)continue;unsigned cost=32*(k+1);for(int j=0;j<4;j++)cost+=vaddvq_u16(vshlq_u16(z[j],vdupq_n_s16(-(int)k)));
     if(cost<best){best=cost;kbest=k;}
    }
    if(best==~0u)die("rice k");
    if(entropy>=3){
     EMIT(kbest,4);
     if(entropy==4){
     for(int base=0;base<32;base+=8){
      uint64_t v[8];unsigned len[8],total=0;
      if((vals[base]|vals[base+1]|vals[base+2]|vals[base+3]|vals[base+4]|vals[base+5]|vals[base+6]|vals[base+7])<16){
       uint64_t a=pair_lut[kbest][vals[base]*16+vals[base+1]],b=pair_lut[kbest][vals[base+2]*16+vals[base+3]],c=pair_lut[kbest][vals[base+4]*16+vals[base+5]],d=pair_lut[kbest][vals[base+6]*16+vals[base+7]];
       unsigned na=a>>56,nb=b>>56,nc=c>>56,nd=d>>56;total=na+nb+nc+nd;
       if(total<=64){uint64_t mask=0x00ffffffffffffffULL,combined=(a&mask)|((b&mask)<<na)|((c&mask)<<(na+nb))|((d&mask)<<(na+nb+nc));EMIT(combined,total);continue;}
      }
      total=0;
      #pragma clang loop unroll(full)
      for(int j=0;j<8;j++){uint64_t t=rice_lut[kbest][vals[base+j]];len[j]=t>>56;v[j]=t&0x00ffffffffffffffULL;total+=len[j];}
      if(total<=64){uint64_t combined=v[0];unsigned shift=len[0];
       #pragma clang loop unroll(full)
       for(int j=1;j<8;j++){combined|=v[j]<<shift;shift+=len[j];}EMIT(combined,total);
      }else for(int j=0;j<8;j++){EMIT(v[j],len[j]);}
     }
    }else for(int base=0;base<32;base+=8){
      uint64_t v[8];unsigned len[8],total=0;
      #pragma clang loop unroll(full)
      for(int j=0;j<8;j++){unsigned q=vals[base+j]>>kbest;len[j]=q+1+kbest;v[j]=((uint64_t)(vals[base+j]&((1u<<kbest)-1))<<(q+1))|((uint64_t)1<<q);total+=len[j];}
      if(total<=64){uint64_t combined=v[0];unsigned shift=len[0];
       #pragma clang loop unroll(full)
       for(int j=1;j<8;j++){combined|=v[j]<<shift;shift+=len[j];}
       EMIT(combined,total);
      }else for(int j=0;j<8;j++){EMIT(v[j],len[j]);}
     }
    }else {
*p++=kbest;
    uint64_t bits=0;unsigned used=0;
    for(int i=0;i<32;i++){
     unsigned q=vals[i]>>kbest,n=q+1+kbest;uint64_t v=((uint64_t)(vals[i]&((1u<<kbest)-1))<<(q+1))|((uint64_t)1<<q);
     bits|=v<<used;unsigned old=used;used+=n;if(used>=64){memcpy(p,&bits,8);p+=8;used-=64;bits=old?v>>(64-old):0;}
    }
    unsigned tail=(used+7)/8;memcpy(p,&bits,tail);p+=tail;
    }
   }
  }
 }
 if(entropy>=3){unsigned tail=(filled+7)/8;memcpy(p,&stream,tail);p+=tail;}
 #undef EMIT
 return p-out;
}
static void unpack_variant(const uint8_t*p,size_t sz,uint16_t*dst){
 const uint8_t*end=p+sz,*base=p;unsigned streambit=0;
 for(int y=0;y<height;y++)for(int x=0;x<W;x+=32){
  unsigned values[32];
  if(entropy==0){
   unsigned h=*p++,b0=h&15,b1=h>>4;
   for(unsigned half=0;half<(b0==b1?1:2);half++){
    unsigned b=half?b1:b0,count=b0==b1?32:16,full=count/8*b/8,rem=count/8*b%8;uint64_t words[8]={0};
    for(unsigned lane=0;lane<8;lane++){for(unsigned k=0;k<full;k++)words[lane]|=(uint64_t)p[k*8+lane]<<(8*k);unsigned bit=lane*rem;for(unsigned k=0;k<rem;k++)words[lane]|=(uint64_t)((p[full*8+(bit+k)/8]>>((bit+k)%8))&1)<<(8*full+k);}
    for(unsigned j=0;j<count;j++)values[half*16+j]=(words[j%8]>>(b*(j/8)))&((1u<<b)-1);p+=count*b/8;
   }
  }else if(entropy==1){unsigned a=*p++,b=*p++,w[4]={a&15,a>>4,b&15,b>>4};for(int j=0;j<4;j++){unsigned width=w[j];uint64_t t=0;if(width>=8){for(int l=0;l<8;l++)values[j*8+l]=*p++;width-=8;memcpy(&t,p,width);for(int l=0;l<8;l++)values[j*8+l]|=((t>>(l*width))&((1u<<width)-1))<<8;}else {memcpy(&t,p,width);for(int l=0;l<8;l++)values[j*8+l]=(t>>(l*width))&((1u<<width)-1);}p+=width;}}
  else {unsigned k,bit;if(entropy>=3){p=base;bit=streambit;k=0;for(int j=0;j<4;j++,bit++)k|=((p[bit/8]>>(bit%8))&1)<<j;}else {k=*p++;bit=0;}for(int i=0;i<32;i++){unsigned q=0;while(!(p[bit/8]&(1u<<(bit%8)))){q++;bit++;if(q>2047)die("unary");}bit++;unsigned r=0;for(unsigned j=0;j<k;j++,bit++)r|=((p[bit/8]>>(bit%8))&1)<<j;values[i]=(q<<k)|r;}if(entropy>=3){streambit=bit;p=base+(bit+7)/8;}else p+=(bit+7)/8;}
  if(p>end)die("decode overrun");
  for(int j=0;j<32;j++){int i=y*W+x+j,c=x+j,l=c>=2?dst[i-2]:0,u=y>=2?dst[i-2*W]:0,ul=(c>=2&&y>=2)?dst[i-2*W-2]:0,pred;
   switch(predictor){case 1:pred=u;break;case 2:pred=l;break;case 3:pred=l+u-ul;if(pred<(l<u?l:u))pred=l<u?l:u;if(pred>(l>u?l:u))pred=l>u?l:u;break;default:pred=(l+u+1)/2;}
   unsigned v=values[j];int r=pred+(v&1?-(int)((v+1)/2):(int)(v/2));if(r<0||r>1023)die("symbol");dst[i]=r;
  }
 }
 if(p!=end)die("length mismatch");
 if(qstep==2)for(int i=0;i<W*height;i++)dst[i]=dst[i]<=qfloor?dst[i]:(dst[i]>=(896+qfloor)/2?dst[i]+(896-qfloor)/2:dst[i]*2-qfloor);
 else if(qstep!=1)for(int i=0;i<W*height;i++)dst[i]*=qstep;
}
