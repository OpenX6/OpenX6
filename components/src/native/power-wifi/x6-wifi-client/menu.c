typedef unsigned char Obj;
typedef struct {int x,y,r,b;} Rect;
typedef void (*Click)(Obj*);
typedef struct {Obj *owner;Click cb;} Slot;
typedef struct {int rssi;char ssid[33];char pad[3];} Network;
typedef struct {unsigned magic,generation,status,count;char message[128],ip[32];Network list[20];} Snapshot;
typedef struct {Obj *app,*v[100];int ids[100],used,active,page,selected,keyset,show,plen,dirty,w,h;unsigned tick,gen;char ssid[33],password[65];Snapshot snap;Obj *list,*rows[24];int rowids[24],rowcount,offset;} State;
#pragma GCC visibility push(hidden)
extern State state;
_Static_assert(sizeof(State)<=4096,"state overflow");
_Static_assert(sizeof(Snapshot)==976,"wire layout");
extern char root_id[],root_class[],rect_class[],text_class[],button_class[],font_resource[],font_class[],arrow_class[],key_bitmap[],bitmap_class[],list_class[],slide_class[];
#pragma GCC visibility pop
extern long previous(void);extern void previous_wifi(Obj*,unsigned long);
extern unsigned ticks(void);extern int buffer_direction(void),direction_vertical(int);
extern Obj *get_auto(void*,void*),*new_object(void*,void*),*load_resource(void*,void*);
extern void group_add(Obj*,Obj*,int),group_remove(Obj*,Obj*),lock_obj(Obj*),unlock_obj(Obj*);
extern void set_bounds(Obj*,Rect),rect_color(Obj*,unsigned),text_color(Obj*,unsigned),text_font(Obj*,Obj*),alignment(Obj*,int);
extern Rect bounds(Obj*);extern void *new_utf8(const char*,int);
extern void text_string(Obj*,void*),key_text(Obj*,void*),key_font(Obj*,Obj*),key_color(Obj*,unsigned),key_bg(Obj*,int),key_fg(Obj*,unsigned),key_height(Obj*,int),key_width(Obj*,unsigned long),arrow_title(Obj*,void*);
extern void key_bitmap_set(Obj*,Obj*);
extern void list_slide(Obj*,Obj*),list_height(Obj*,int),list_count(Obj*,int),list_item_class(Obj*,void*),list_offset(Obj*,int),clip_views(Obj*,int);
extern void restack_behind(Obj*,Obj*,Obj*);
extern Slot new_slot(Obj*,Click);
static long sc(long n,long a,long b,long c,long d){register long x0 __asm__("x0")=a,x1 __asm__("x1")=b,x2 __asm__("x2")=c,x3 __asm__("x3")=d,x8 __asm__("x8")=n;__asm__ volatile("svc 0":"+r"(x0):"r"(x1),"r"(x2),"r"(x3),"r"(x8):"memory","cc");return x0;}
void *memcpy(void*d,const void*s,unsigned long n){char*a=d;const char*b=s;while(n--)*a++=*b++;return d;}
static void zero(void *v,int n){char*p=v;while(n--)*p++=0;}
static int len(const char*s){int n=0;while(s[n])n++;return n;}
static void copy(char*d,const char*s,int n){int i=0;for(;i<n-1&&s[i];i++)d[i]=s[i];d[i]=0;}
static void *str(const char*s){return new_utf8(s,len(s));}
static void clear_views(void){if(state.list){state.offset=*(int*)(state.list+0x13c);list_slide(state.list,0);state.list=0;}state.rowcount=0;for(int i=state.used-1;i>=0;i--){Obj*v=state.v[i];if(*(Obj**)(v+0x30)==state.app)group_remove(state.app,v);unlock_obj(v);state.v[i]=0;}state.used=0;}
static void close(void){clear_views();if(state.app)unlock_obj(state.app);state.app=0;state.active=0;zero(state.password,65);state.plen=0;}
static int send(unsigned action){
 char b[102];zero(b,102);*(unsigned*)b=action;copy(b+4,state.ssid,33);if(action==2)copy(b+37,state.password,65);
 long fd=sc(56,-100,(long)"/run/x6-wifi-menu/command.tmp",0xa0241,0600);if(fd<0)return 0;
 int ok=sc(64,fd,(long)b,102,0)==102;sc(57,fd,0,0,0);zero(b,102);
 if(ok)ok=sc(38,-100,(long)"/run/x6-wifi-menu/command.tmp",-100,(long)"/run/x6-wifi-menu/command")==0;
 if(ok){state.snap.status=action==1?1:2;copy(state.snap.message,action==1?"Scanning...":"Please wait...",128);state.dirty=1;}
 return ok;
}
static int read_status(void){Snapshot s;long fd=sc(56,-100,(long)"/run/x6-wifi-menu/status",0xa0800,0);if(fd<0)return 0;long n=sc(63,fd,(long)&s,sizeof(s),0);sc(57,fd,0,0,0);if(n!=sizeof(s)||s.magic!=0x57494649||s.count>20)return 0;if(state.gen==s.generation)return 0;state.gen=s.generation;state.snap=s;state.dirty=1;return 1;}
static const char *keys(void){if(state.keyset==1)return "1234567890QWERTYUIOPASDFGHJKL@ZXCVBNM_-.";if(state.keyset==2)return "!@#$%^&*()[]{}<>/\\|~`-_=+;:'\",.?0123456789";return "1234567890qwertyuiopasdfghjkl@zxcvbnm_-.";}
static void click(Obj*o){
 int id=-1;for(int j=0;j<state.rowcount;j++)if(state.rows[j]==o && *(Obj**)(o+0x30)==state.list)id=100+state.rowids[j];for(int i=0;i<state.used;i++)if(state.v[i]==o){id=state.ids[i];break;}
 if(id<0)return;
 if(id==1){if(state.active==2){state.active=1;zero(state.password,65);state.plen=0;}else close();state.dirty=1;return;}
 if(id==2){send(1);return;}if(id==3){send(3);return;}
 if(id==4){state.page=state.page?state.page-1:0;state.dirty=1;return;}
 if(id==5){if((state.page+1)*4<(int)state.snap.count)state.page++;state.dirty=1;return;}
 if(id>=100&&id<120){if(state.snap.status==1||state.snap.status==2)return;state.selected=id-100;copy(state.ssid,state.snap.list[state.selected].ssid,33);state.active=2;state.keyset=0;state.show=0;state.plen=0;zero(state.password,65);state.dirty=1;return;}
 if(id==6){state.keyset=(state.keyset+1)%3;state.dirty=1;return;}
 if(id==7){if(state.plen)state.password[--state.plen]=0;state.dirty=1;return;}
 if(id==8){state.show=!state.show;state.dirty=1;return;}
 if(id==9){if(send(2)){state.active=1;zero(state.password,65);state.plen=0;}state.dirty=1;return;}
 char c=0;if(id>=200&&id<240){const char*k=keys();if(id-200<len(k))c=k[id-200];}if(id==10)c=' ';
 if(c&&state.plen<63){state.password[state.plen++]=c;state.password[state.plen]=0;state.dirty=1;}
}
static Obj *add(char*cls,Rect r,int id){if(state.used>=100)return 0;Obj*v=new_object(cls,0);if(!v)return 0;int i=state.used++;state.v[i]=v;state.ids[i]=id;lock_obj(v);group_add(state.app,v,0);set_bounds(v,r);return v;}
static void text(const char*s,Rect r){Obj*v=add(text_class,r,0);if(!v)return;text_font(v,load_resource(font_resource,font_class));text_color(v,0xffffffff);alignment(v,18);text_string(v,str(s));}
static void button(const char*s,Rect r,int id){Obj*v=add(button_class,r,id);if(!v)return;key_bitmap_set(v,load_resource(key_bitmap,bitmap_class));key_bg(v,1);key_color(v,0xff343434);key_fg(v,0xffffffff);key_font(v,load_resource(font_resource,font_class));key_height(v,r.b-r.y);key_width(v,(unsigned long)(r.r-r.x)|((unsigned long)(r.r-r.x)<<32));key_text(v,str(s));set_bounds(v,r);*(Slot*)(v+0x2e8)=new_slot(v,click);}
static void load_item(Obj*list){
 if(list!=state.list)return;int i=*(int*)(list+0x134);Obj*v=*(Obj**)(list+0xa0);if(!v||i<0||i>=(int)state.snap.count)return;
 int slot=state.rowcount;for(int j=0;j<state.rowcount;j++)if(state.rows[j]==v){slot=j;break;}
 if(slot>=24)return;if(slot==state.rowcount)state.rowcount++;state.rows[slot]=v;state.rowids[slot]=i;
 int w=state.w-24;key_bitmap_set(v,load_resource(key_bitmap,bitmap_class));key_bg(v,1);key_color(v,0xff343434);key_fg(v,0xffffffff);key_font(v,load_resource(font_resource,font_class));key_height(v,80);key_width(v,(unsigned long)w|((unsigned long)w<<32));key_text(v,str(state.snap.list[i].ssid));set_bounds(v,(Rect){0,0,w,80});*(Slot*)(v+0x2e8)=new_slot(v,click);
}
static void draw(void){
 clear_views();int w=state.w,h=state.h;
 button("",(Rect){0,0,w,h},0);Obj*b=add(rect_class,(Rect){0,0,w,h},0);if(b)rect_color(b,0xff181818);
 button("Back",(Rect){8,8,92,56},1);
 text(state.active==2?"Wi-Fi Password":"Connect Wi-Fi",(Rect){96,8,w-8,56});
 if(state.active==2){
  text(state.ssid,(Rect){8,60,w-8,96});char hidden[66];zero(hidden,66);for(int i=0;i<state.plen;i++)hidden[i]='*';
  const char*p=state.show?state.password:hidden;int skip=len(p)>24?len(p)-24:0;text(state.plen?p+skip:"Password / blank uses saved",(Rect){8,96,w-8,140});
  int y=148,kh=(h-148-70)/4,cw=(w-16)/10;const char*k=keys();int n=len(k);
  for(int i=0;i<40&&i<n;i++){char t[2]={k[i],0};button(t,(Rect){8+(i%10)*cw,y+(i/10)*kh,6+(i%10+1)*cw,y+(i/10+1)*kh-4},200+i);}
  int bw=(w-16)/5;const char*labels[]={state.keyset==0?"ABC":state.keyset==1?"#+=":"abc","Space",state.show?"Hide":"Show","Del","Join"};
  for(int i=0;i<5;i++)button(labels[i],(Rect){8+i*bw,h-64,6+(i+1)*bw,h-8},i==0?6:i==1?10:i==2?8:i==3?7:9);
 }else{
  text(state.snap.message,(Rect){8,60,w-8,102});text(state.snap.ip,(Rect){8,100,w-8,132});
  Rect area={12,142,w-12,h-120};
  Obj*list=add(list_class,area,0);state.list=list;
  Obj*slide=add(slide_class,area,0);
  if(list&&slide){
   restack_behind(state.app,slide,list);
   clip_views(list,1);*(Slot*)(list+0xe0)=new_slot(list,load_item);
   list_item_class(list,button_class);list_height(list,86);list_slide(list,slide);list_count(list,state.snap.count);list_offset(list,state.offset);
  }
  button("Scan",(Rect){12,h-108,w/2-5,h-60},2);button("Disconnect",(Rect){w/2+5,h-108,w-12,h-60},3);
  text("Swipe to browse / Saved on camera",(Rect){12,h-54,w-12,h-6});
 }
 state.dirty=0;
}
static void open_menu(Obj*unused){if(state.active)return;Obj*g=get_auto(root_id,root_class);Obj*app=g?*(Obj**)(g+0x7d0):0;if(!app)return;state.app=app;lock_obj(app);state.active=1;state.page=0;state.offset=0;state.gen=0;state.dirty=1;read_status();send(1);}
void wifi_entry(Obj*page,unsigned long arg){previous_wifi(page,arg);Obj*r=new_object(arrow_class,0);if(!r)return;group_add(page,r,0);arrow_title(r,str("Connect Wi-Fi"));*(Slot*)(r+0x4c0)=new_slot(page,open_menu);}
long tick_entry(void){long r=previous();unsigned now=ticks();if(now-state.tick<200)return r;state.tick=now;if(!state.active)return r;Rect box=bounds(state.app);int v=direction_vertical(buffer_direction()),w=v?480:600,h=v?600:480;if(w>box.r-box.x)w=box.r-box.x;if(h>box.b-box.y)h=box.b-box.y;if(w<280||h<300){close();return r;}if(w!=state.w||h!=state.h){state.w=w;state.h=h;state.dirty=1;}if(state.active==1)read_status();if(state.dirty)draw();return r;}
