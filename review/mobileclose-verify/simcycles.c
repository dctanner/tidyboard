/* Run inert AVR cycle fixture on simavr, no target/flash connection or operational image. */
#include <assert.h>
#include <string.h>
#include <stdio.h>
#include <simavr/sim_elf.h>
static int address(elf_firmware_t *f,const char*n){for(unsigned i=0;i<f->symbolcount;i++)if(!strcmp(f->symbol[i]->symbol,n))return f->symbol[i]->addr&65535;return -1;}
int main(int argc,char**argv){assert(argc==2);elf_firmware_t f={0};assert(elf_read_firmware(argv[1],&f)==0);avr_t*a=avr_make_mcu_by_name("atmega328p");avr_init(a);a->frequency=16000000;avr_load_firmware(a,&f);int d=address(&f,"done"),s=address(&f,"stamps");assert(d>=0&&s>=0);while(a->cycle<400000&&!a->data[d])avr_run(a);printf("Virtual Timer1: trigger2, epoch complete, codec complete, two-lookahead tick complete (0.5us ticks); remaining peak frames; pack/motor/five upper mA:\n");for(int i=0;i<8;i++)printf("%s%u",i?" ":"",a->data[s+i*2]+256*a->data[s+i*2+1]);printf("\nfixture result %d (10=pass), no pins actuated\n",a->data[d]);return a->data[d]!=10;}
