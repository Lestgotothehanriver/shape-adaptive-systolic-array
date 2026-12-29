#include "Vbanked.h"
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>

static Vbanked d;
static void tick() {
    d.clk=0; d.eval();
    d.clk=1; d.eval();
}
static void check(bool ok) {
    if (!ok) throw std::runtime_error("banked scoreboard failed");
}
static void load(unsigned bank, unsigned addr, uint32_t value) {
    d.load=1; d.bank=bank; d.addr=addr; d.word_in=value; tick();
}
static void run(unsigned m,unsigned k,unsigned n,unsigned stripes,bool stall) {
    d.force_fixed=MODE==2;
    d.m=m; d.n=n; d.k=k; d.stripe3=stripes==3;
    std::vector<int> a(m*k), b(k*n), c(m*n);
    std::vector<bool> seen(m*n);
    // Same operands across architectures and layouts. Poison unused bytes.
    uint32_t seed=12345+m*65536+k*256+n;
    auto sample=[&](){ seed=1664525u*seed+1013904223u; return int(seed>>24)-128; };
    for(auto& x:a) x=sample();
    for(auto& x:b) x=sample();
    for(unsigned z=0;z<k;z++){
        for(unsigned i=0;i<m;i+=4){
            uint32_t word=0;
            for(unsigned l=0;l<4;l++)
                word|=uint32_t((i+l<m?a[(i+l)*k+z]:91)&255)<<(8*l);
            load((i/4)%2,2048+(i/8)*128+z,word);
        }
        for(unsigned j=0;j<n;j+=4){
            uint32_t word=0;
            for(unsigned l=0;l<4;l++)
                word|=uint32_t((j+l<n?b[z*n+j+l]:-37)&255)<<(8*l);
            unsigned map[]={2,3,1};
            load(map[(j/4)%stripes],(j/4/stripes)*128+z,word);
        }
        for(unsigned i=0;i<m;i++)
            for(unsigned j=0;j<n;j++) c[i*n+j]+=a[i*k+z]*b[z*n+j];
    }
    d.load=0; d.start=1; tick(); d.start=0;
    unsigned cycles=0, extra=0, reads=0, checked=0, waits=0;
    while(!d.done){
        d.out_ready=!stall || cycles%5!=2; d.eval();
        extra+=d.replay; reads+=d.accepted;
        if(d.out_valid){
            unsigned i=d.out_row,j=d.out_col;
            check(i<m && j<n);
            waits+=!d.out_ready;
            for(unsigned l=0;l<4;l++){
                check(bool(d.keep&(1<<l))==(j+l<n));
                if(j+l>=n) continue;
                unsigned p=i*n+j+l;
                check(!seen[p] && d.data_out[l]==uint32_t(c[p]));
                if(d.out_ready){seen[p]=true; checked++;}
            }
        }
        tick(); check(++cycles<100000);
    }
    check(checked==m*n);
    std::cout<<MODE<<','<<stripes<<','<<m<<','<<k<<','<<n<<','<<stall<<','
             <<cycles<<','<<extra<<','<<reads<<','<<waits<<','<<checked<<'\n';
}
int main(){
    d.reset=1; tick(); d.reset=0;
    for(unsigned m:{1,2,4,5,8,9,12,13,16})
        for(unsigned k:{1,7,128})
            for(unsigned n:{1,4,5,8,9,11,12,13,16,17,20,23,24,25,31,64,127,128})
                for(unsigned s:{2,3}) run(m,k,n,s,false);
    for(unsigned m=1;m<=16;m++)
        for(unsigned s:{2,3}) run(m,13,5+7*m,s,true);
    d.final();
}
