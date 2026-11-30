#define X6_TEST
#include "x6_trust_usb.c"
static void reset(unsigned injection){
 memset(mock_maps,0,sizeof(mock_maps));
 for(int i=0;i<2;i++){mock_maps[i].id=i;mock_maps[i].v[0x4704]=9;mock_maps[i].v[0x4705]=2;mock_maps[i].v[0x4744]=7;mock_maps[i].v[0x4746]=0x80;}
 mock_maps[0].v[0x4708]=0x10;expires=0;ready=suspended=stopping=dirty=active=fault=false;gate_lock=0;io=writes=0;fail_at=injection;now=1000000000ULL;fail_registration=0;
}
static void tick(void){loop=0;thread(NULL);}
static void closed(void){assert(!active&&!dirty&&mock_maps[1].v[0x4744]==7&&mock_maps[0].v[0x4744]==7);}
int main(void){
 reset(0);assert(!start());tick();closed();assert(writes==0);
 assert(lease_set("2",NULL)==-EINVAL);closed();
 assert(!lease_set("1",NULL));tick();assert(active&&mock_maps[1].v[0x4744]==0);
 now+=1600000000ULL;tick();closed();
 assert(!lease_set("1",NULL));tick();assert(active);assert(!lease_set("0",NULL));closed();
 assert(!lease_set("1",NULL));tick();assert(active);assert(pm_event(NULL,PM_SUSPEND_PREPARE,NULL)==NOTIFY_OK);closed();assert(lease_set("1",NULL)==-EAGAIN);
 pm_event(NULL,PM_POST_SUSPEND,NULL);tick();closed();assert(!expires);
 assert(!lease_set("1",NULL));tick();mock_maps[1].v[0x4776]=200;tick();closed();assert(fault);assert(lease_set("1",NULL)==-EAGAIN);
 assert(!lease_set("0",NULL));mock_maps[1].v[0x4776]=0;assert(!lease_set("1",NULL));tick();assert(active);mock_maps[0].v[0x4708]|=1;tick();closed();assert(fault);stop();closed();
 for(unsigned f=1;f<140;f++){
  reset(f);int r=start();if(!r){lease_set("1",NULL);tick();now+=1600000000ULL;tick();tick();stop();}closed();
 }
 for(unsigned f=1;f<=3;f++){
  reset(0);assert(!start());lease_set("1",NULL);tick();assert(active);fail_at=io+f;pm_event(NULL,PM_SUSPEND_PREPARE,NULL);tick();stop();closed();
 }
 reset(0);assert(!start());lease_set("1",NULL);tick();assert(active);reboot_event(NULL,0,NULL);closed();assert(lease_set("1",NULL)==-ENODEV);stop();
 for(int r=1;r<=2;r++){reset(0);fail_registration=r;assert(start()<0);closed();assert(writes==0);}
 for(unsigned ac=0;ac<2;ac++) for(unsigned st=0;st<256;st++) for(unsigned ba=0;ba<256;ba++) {
  reset(0);assert(!start());mock_maps[0].v[0x4708]=st;mock_maps[1].v[0x4776]=ba;
  active=ac;unsigned before=io;int v=safe();assert(io-before==5);
  assert(v==(((st&7)||ba>(ac?20:8))?-ECANCELED:0));
  assert(diag_stage==6&&diag_primary==st&&diag_batt==ba);
  assert(diag_reason==((st&7?1:0)|(ba>(ac?20:8)?2:0)));active=false;stop();
 }
 reset(0);assert(!start());mock_maps[1].v[0x4776]=9;lease_set("1",NULL);tick();closed();assert(fault);
 lease_set("0",NULL);mock_maps[1].v[0x4776]=0;lease_set("1",NULL);tick();assert(active);
 mock_maps[1].v[0x4776]=9;tick();assert(active&&!fault);
 mock_maps[1].v[0x4776]=20;tick();assert(active&&!fault);
 mock_maps[1].v[0x4776]=21;tick();closed();assert(fault);stop();
 reset(0);assert(!start());lease_set("1",NULL);tick();mock_maps[1].v[0x4776]=9;tick();assert(active);
 now+=1600000000ULL;tick();closed();stop();
 puts("PASS real guard code: default Off, expiry, explicit Off, suspend/resume, battery return, system alarm, shutdown, unload, invalid command, registration failures and 142 I/O faults");
}
