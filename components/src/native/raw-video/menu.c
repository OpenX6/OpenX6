typedef unsigned char Obj;
#define H __attribute__((visibility("hidden")))
extern H unsigned raw_state,last_rate;
extern H char model_class[],int_list[],str_list[];
extern Obj *spec_model(Obj*,int),*new_object(void*,void*);
extern void lock_obj(Obj*),unlock_obj(Obj*),set_int_len(Obj*,int),set_str_len(Obj*,int),set_option_int(Obj*,int,int),set_option_str(Obj*,int,void*);
extern void *new_string(const char*),*stock_name(Obj*,int);
extern int stock_count(Obj*),stock_val(Obj*,int),stock_cur(Obj*);
extern void stock_hud(Obj*,void*);
extern void signal_file(const char*,unsigned char);
extern int status_text(const char*,char*);
typedef struct {Obj*m[5];unsigned initialized,family,res,compression; Obj*group; } Extra;
extern H Extra extra;
static const char*name(int v){return v==1?"12K 5760":v==4?"12K 6000":v==5?"11K Crop":v==2?"10K Crop":v==3?"8K Crop":"8K";}
static int rates[3]={60,50,30};
static void init(void){if(!extra.initialized){extra.initialized=1;extra.res=0;extra.family=raw_state==31||raw_state==32;signal_file("/run/x5-raw-mode/profile",extra.family?31:raw_state);}}
static int fps(void){return raw_state==31||raw_state==32?30:raw_state;}
static int profile(void){if(extra.family)return 31;if(extra.res==1)return 44;if(extra.res==4)return 45;if(extra.res==5)return 49;if(extra.res==2)return 46;if(extra.res==3)return fps()==50?43:42;return fps();}
static int count(int type){if(type==4)return 1;if(type==2)return 2;if(type==1)return extra.family?1:6;if(type==3)return extra.family||extra.res==1||extra.res==4||extra.res==5||extra.res==2?1:extra.res==3?2:3;return 1;}
static int value(int type,int ix){if(type==4)return ix;if(type==2)return ix;if(type==1)return extra.family?0:(int[]){4,1,5,2,3,0}[ix];if(type==3)return count(3)==1?30:rates[ix];return 0;}
static const char*label(int type,int v){if(type==4)return !extra.family&&extra.res==2?"5120":extra.family||extra.res!=1?"Default":v?"6000":"5760";if(type==2)return v?"Single Lens":"Dual Lens";if(type==1)return name(v);return v==60?"60":v==50?"50":"30";}
static int get(Obj*m){init();for(int t=1;t<5;t++)if(extra.m[t]==m)return t==2?(int)extra.family:t==1?(int)extra.res:t==4?(!extra.family&&extra.res==1?(int)extra.compression:0):fps();return 0;}
typedef struct{void*self,*getter,*setter;} Ref;
extern H void selectable_get(void),selectable_set(void);
extern void notify_ref(const Ref*,int);
static int get(Obj*);static void set(Obj*,int);
extern void rebuild_rows(Obj*),layout_rows(Obj*),set_title_text(Obj*,void*);
H void*row_name(Obj*,int);
static void fill(int type){Obj*m=extra.m[type];if(!m)return;Obj*vals=*(Obj**)(m+0x60),*texts=*(Obj**)(m+0x68);int n=count(type);set_int_len(vals,n);set_str_len(texts,n);for(int i=0;i<n;i++){int v=value(type,i);set_option_int(vals,i,v);set_option_str(texts,i,new_string(label(type,v)));}Ref list={m,selectable_get,selectable_set};notify_ref(&list,0);Ref selected={m,get,set};notify_ref(&selected,0);}
static void set(Obj*m,int v){char busy[64];if(!raw_state||(status_text("/run/x5-raw-mode/busy",busy)&&busy[0]=='1'))return;init();int type=0;for(int i=1;i<5;i++)if(extra.m[i]==m)type=i;if(!type)return;int valid=0;for(int i=0;i<count(type);i++)if(value(type,i)==v)valid=1;if(!valid)return;
 if(type==2){extra.family=v;if(v)extra.res=0;}else if(type==1)extra.res=v;else if(type==4)extra.compression=v;
 int f=type==3?v:fps();if(extra.family)f=31;else if(extra.res==1||extra.res==4||extra.res==5||extra.res==2)f=30;else if(extra.res==3 && f!=50 && f!=60)f=60;else if(f!=30&&f!=50&&f!=60)f=30;
 raw_state=last_rate=f;signal_file("/run/x5-raw-mode/profile",profile());signal_file("/run/x5-raw-mode/select",f);for(int i=1;i<5;i++)fill(i);if(extra.group)set_title_text(extra.group+0x420,row_name(0,1));
}
H Obj*raw_spec(Obj*spec,int type){if(!raw_state||type<1||type>4)return spec_model(spec,type);Obj*orig=type==4?0:spec_model(spec,type);if(type!=4&&!orig)return orig;init();Obj*m=extra.m[type];if(!m){m=new_object(model_class,0);if(!m)return orig;lock_obj(m);Obj*v=new_object(int_list,0),*n=new_object(str_list,0);if(!v||!n){unlock_obj(m);return orig;}*(Obj**)(m+0x60)=v;*(Obj**)(m+0x68)=n;*(Obj**)(m+0x40)=m;*(void**)(m+0x48)=get;*(void**)(m+0x50)=set;extra.m[type]=m;fill(type);}return m;}
H int row_count(Obj*m){if(!raw_state)return stock_count(m);init();return 3;}
H int row_value(Obj*m,int i){return raw_state?(i==0?2:i==1?1:i==2?3:4):stock_val(m,i);}
H void*row_name(Obj*o,int t){if(!raw_state)return stock_name(o,t);init();if(t==2)return new_string("Lenses");if(t==1)return new_string("Resolution");if(t==3)return new_string("Frame Rate");return stock_name(o,t);}

H void hud(Obj*b,void*s){if(!raw_state){stock_hud(b,s);return;}init();char text[48];const char*title=extra.family?"8K Single":extra.res==1?"12K 5760":extra.res==4?"12K 6000":extra.res==5?"11K Crop":extra.res==2?"10K Crop":extra.res==3?"8K Crop":"RAW 8K";int n=0;while(title[n]){text[n]=title[n];n++;}text[n++]=' ';int f=fps();text[n++]='0'+f/10;text[n++]='0'+f%10;text[n]=0;stock_hud(b,new_string(text));}
typedef struct{int x0,y0,x1,y1;} Rect;
extern void native_group_bounds(Obj*,Rect);
H void group_bounds(Obj*g,Rect r){
 if(!raw_state){native_group_bounds(g,r);return;}
 unsigned anchor=*(unsigned*)(g+0xb8);
 *(unsigned*)(g+0xb8)=anchor&~0xf0u;
 r.y0=65;r.y1=545;native_group_bounds(g,r);
 *(unsigned*)(g+0xb8)=anchor;
}
extern void stock_layout(Obj*,int,Obj*),set_bounds(Obj*,Rect),set_item_height(Obj*,int),set_title_padding(Obj*,int),set_item_range(Obj*,unsigned long),set_extra_hot(Obj*,int),invalidate(Obj*);
extern void *load_font(void*,void*);
extern H char small_title[],font_class[];
extern void row_option_font(Obj*,void*),set_option_padding(Obj*,int);
extern void native_option_font(Obj*,void*);
H void option_font(Obj*o,void*f){native_option_font(o,raw_state?load_font(small_title,font_class):f);}
H void row_layout(Obj*g,int ix,Obj*m){
 if(raw_state){Rect gr=*(Rect*)(g+0x50);int height=gr.y1-gr.y0;
  if(height>=320&&height<=600&&(gr.y0!=65||gr.y1!=545)){gr.y0=65;gr.y1=545;set_bounds(g,gr);}}
 stock_layout(g,ix,m);
 if(!raw_state)return;
 int t=*(int*)(m+0x7a0);if(t<1||t>4||*(Obj**)(m+0x768)!=extra.m[t])return;
 if(t==1&&extra.group!=m){lock_obj(m);if(extra.group)unlock_obj(extra.group);extra.group=m;}
 set_title_text(m+0x420,row_name(0,t));
 // Stock 50px font scaled to 48px; previous stock face was 40px.
 Obj*picker=*(Obj**)(m+0x760);
 if(picker){*(unsigned*)(picker+0xb78)=0x3f2c0831;*(unsigned*)(picker+0xb7c)=0x3f75c28f;}
 row_option_font(m,load_font(small_title,font_class));
 set_option_padding(m,20);

 Rect r=*(Rect*)(m+0x50),gr=*(Rect*)(g+0x50);int h=(gr.y1-gr.y0)/row_count(0);
 if(h<80||h>200)return;
 set_item_height(m,50);set_title_padding(m,0);set_extra_hot(m,0);
 set_item_range(m,((unsigned long)(gr.x1-gr.x0-40)<<32));
 r.y0=ix*h;r.y1=r.y0+h;set_bounds(m,r);invalidate(m);
}
