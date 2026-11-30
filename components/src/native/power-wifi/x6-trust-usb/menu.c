typedef unsigned char Object;
typedef struct {Object *owner;void (*click)(Object*);} Slot;
__attribute__((visibility("hidden"))) extern char switch_class[];
extern void *new_object(void*,void*),*new_string(const char*);
extern void group_add(Object*,Object*,int),switch_title(Object*,void*),switch_checked(Object*,int);
extern Slot new_slot(Object*,void(*)(Object*));
#define PREF "/data/x6-owner-features/trust-usb-power"
static long sys(long nr,long a,long b,long c,long d){
 register long x0 __asm__("x0")=a,x1 __asm__("x1")=b,x2 __asm__("x2")=c,x3 __asm__("x3")=d,x8 __asm__("x8")=nr;
 __asm__ volatile("svc 0":"+r"(x0):"r"(x1),"r"(x2),"r"(x3),"r"(x8):"memory","cc");return x0;
}
static unsigned read_pref(const char *path){
 long fd=sys(56,-100,(long)path,0xa0800,0);
 if(fd>=0){sys(57,fd,0,0,0);return 2;}return 1;
}
static void commit(Object *row,const char *path,unsigned *cache){
 if(row[0xb88]){
  long fd=sys(56,-100,(long)path,0xa08c1,0600);
  if(fd>=0){sys(82,fd,0,0,0);sys(57,fd,0,0,0);}
 }else sys(35,-100,(long)path,0,0);
 long dir=sys(56,-100,(long)"/data/x6-owner-features",0xa4000,0);
 if(dir>=0){sys(82,dir,0,0,0);sys(57,dir,0,0,0);}
 *cache=read_pref(path);switch_checked(row,*cache==2);
}
void clicked(Object *r){unsigned cache;commit(r,PREF,&cache);}
void power_row(Object *page){
 Object *r=new_object(switch_class,0);if(!r)return;
 group_add(page,r,0);switch_title(r,new_string("Trust USB Power"));
 switch_checked(r,read_pref(PREF)==2);*(Slot*)(r+0x4c0)=new_slot(r,clicked);
}
