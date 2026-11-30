typedef unsigned char Object;
typedef struct {Object *owner;void (*click)(Object*);} Slot;
__attribute__((visibility("hidden"))) extern unsigned global_state,face_state;
__attribute__((visibility("hidden"))) extern char switch_class[];
extern void *new_object(void*,void*),*new_string(const char*);
extern void group_add(Object*,Object*,int),switch_title(Object*,void*),switch_checked(Object*,int);
extern Slot new_slot(Object*,void(*)(Object*));
#define HINT "/data/x6-owner-features/disable-low-light-hints"
#define FACE "/data/x6-owner-features/disable-face-detection"
static long sys(long nr,long a,long b,long c,long d){
 register long x0 __asm__("x0")=a,x1 __asm__("x1")=b,x2 __asm__("x2")=c,x3 __asm__("x3")=d,x8 __asm__("x8")=nr;
 __asm__ volatile("svc 0":"+r"(x0):"r"(x1),"r"(x2),"r"(x3),"r"(x8):"memory","cc");return x0;
}
static unsigned read_pref(const char *path){
 long fd=sys(56,-100,(long)path,0xa0800,0);
 if(fd>=0){sys(57,fd,0,0,0);return 2;}return 1;
}
void load_global(void){global_state=read_pref(HINT);face_state=read_pref(FACE);}
static void commit(Object *row,const char *path,unsigned *cache){
 if(row[0xb88]){
  long fd=sys(56,-100,(long)path,0xa08c1,0600);
  if(fd>=0){sys(82,fd,0,0,0);sys(57,fd,0,0,0);}
 }else sys(35,-100,(long)path,0,0);
 long dir=sys(56,-100,(long)"/data/x6-owner-features",0xa4000,0);
 if(dir>=0){sys(82,dir,0,0,0);sys(57,dir,0,0,0);}
 *cache=read_pref(path);switch_checked(row,*cache==2);
}
void hint_clicked(Object *r){commit(r,HINT,&global_state);}
void face_clicked(Object *r){commit(r,FACE,&face_state);}
extern void create_subpage(Object*,void*,int,void*,void*,void*,void*);
extern void page_title(Object*,void*),arrow_title(Object*,void*);
extern void *load_font(void*,void*);
extern void title_font(Object*,void*);
__attribute__((visibility("hidden"))) extern char small_title[],font_class[];
__attribute__((visibility("hidden"))) extern char page_class[],arrow_class[];
void open_choices(Object *parent){
 if(*(Object**)(parent+0xa8))return;
 create_subpage(parent,page_class,0,0,0,0,0);
 Object *page=*(Object**)(parent+0xa8);
 if(!page || *(void**)page!=page_class)return;
 page_title(page+0x338,new_string("AI Behavior Control"));
 title_font(page+0x338+0x1f78,load_font(small_title,font_class));
 load_global();
 Object *r=new_object(switch_class,0);if(!r)return;
 group_add(page,r,0);switch_title(r,new_string("Disable Low-light Hints"));
 switch_checked(r,global_state==2);*(Slot*)(r+0x4c0)=new_slot(r,hint_clicked);
 r=new_object(switch_class,0);if(!r)return;
 group_add(page,r,0);switch_title(r,new_string("Disable Face Detection"));
 switch_checked(r,face_state==2);*(Slot*)(r+0x4c0)=new_slot(r,face_clicked);
}
void hint_row(Object *page){
 Object *r=new_object(arrow_class,0);if(!r)return;
 group_add(page,r,0);arrow_title(r,new_string("AI Behavior Control"));
 *(Slot*)(r+0x4c0)=new_slot(page,open_choices);
}
extern void create_component(Object*,void*),frame_visible(Object*,int);
extern void *get_auto(void*,void*);
__attribute__((visibility("hidden"))) extern char app_id[],app_class[];
void hide_face_manager(Object *m){
 create_component(m,0);
 Object *app=get_auto(app_id,app_class);
 if(app)*(Object**)(app+0x7e0)=0;
}
void hide_ptz_manager(Object *m){create_component(m,0);}
void hide_face_frames(Object *page){
 for(unsigned i=0;i<10;i++){
  Object *frame=*(Object**)(page+0x270+8*i);
  if(frame)frame_visible(frame,0);
 }
}
