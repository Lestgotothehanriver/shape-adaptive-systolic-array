// Packed memory responder and scoreboard. No latency model in this executable.
#include "Vengine.h"
#include "verilated_vcd_c.h"
#include <iostream>
#include <fstream>
#include <vector>
#include <algorithm>
#include <stdexcept>
using namespace std;
static Vengine* d;
static VerilatedVcdC* trace=nullptr;
static uint64_t ticks;
static uint32_t id;
void require(bool good,const char* what) {
    if(!good) throw runtime_error("case "+to_string(id)+" "+what);
}
void tick(){
    d->clk=0; d->eval();
    if(trace) trace->dump(ticks++);
    d->clk=1; d->eval();
    if(trace) trace->dump(ticks++);
}
void reset(){
    d->reset=1; d->start=0; tick(); d->reset=0;
    require(!d->busy && !d->done && !d->out_valid,"reset");
}
int main(int argc,char** argv){
    Verilated::commandArgs(argc,argv);
    Verilated::traceEverOn(true);
    d=new Vengine;
    ifstream f(argv[1],ios::binary);
    require(f.good(),"input file");
    cout<<"id,cycles,reads,writes,split_reads,stalls,checked\n";
    reset();
    // Abort a partially consumed job, then immediately start the regression.
    d->m=4; d->n=17; d->k=7; d->start=1; tick(); d->start=0;
    d->in_valid=1; tick(); tick(); require(d->busy && d->inner==1,"abort setup");
    reset();
    uint32_t h[7];
    while(f.read((char*)h,sizeof(h))){
        id=h[0];
        const unsigned m=h[1],k=h[2],n=h[3],period=h[5],stress=h[6];
        vector<uint8_t> A(m*k),B(k*n),seen(m*n);
        vector<uint32_t> C(m*n);
        f.read((char*)A.data(),A.size()); f.read((char*)B.data(),B.size());
        f.read((char*)C.data(),C.size()*4);
        require(f.good(),"truncated");
        if(id==0 && argc>2){
            trace=new VerilatedVcdC;
            d->trace(trace,99); trace->open(argv[2]);
        }
        d->m=m; d->k=k; d->n=n; d->force_fixed=h[4];
        d->in_valid=0; d->out_ready=0; d->start=1; tick(); d->start=0;
        require(d->busy && !d->done,"start");
        // Live command pins may change after acceptance.
        d->m=0; d->k=0; d->n=0; d->force_fixed=0;
        unsigned cycles=0,reads=0,writes=0,splits=0,waits=0,checked=0,cool=0;
        while(!d->done){
            require(d->busy && cycles<10000000,"timeout or busy");
            d->in_valid=(!cool && (!stress || cycles%7!=3));
            d->out_ready=(!stress || cycles%5!=1);
            if(d->in_ready){
                if(cool) --cool;
                unsigned y=d->row0,x=d->col0,z=d->inner;
                require(y<m && x<n && z<k,"read address");
                auto a=[&](unsigned i){return y+i<m ? A[(y+i)*k+z] : 0;};
                auto b=[&](unsigned j){return x+j<n ? B[z*n+x+j] : 0;};
                for(unsigned i=0;i<(MODE==2?5:4);++i) d->data_in[i]=0;
                auto put=[&](int p,uint32_t value){d->data_in[p/4]|=value<<(8*(p%4));};
                for(int i=0;i<8;++i){
                    put(i,d->split && i>=4 ? b(i+4) : a(i));
                    put(8+i,b(i));
                }
                if(MODE==2 && d->split) for(int i=0;i<4;++i) put(16+i,b(12+i));
                if(d->in_valid){
                    ++reads; splits+=d->split;
                    cool=(z+1==k ? 0 : period-1);
                } else ++waits;
            }
            if(d->out_valid){
                unsigned y=d->out_row,x=d->out_col;
                require(y<m && x<n && d->keep,"write address");
                for(unsigned i=0;i<4;++i){
                    bool valid=d->keep&(1<<i);
                    require(valid==(x+i<n),"keep");
                    if(valid){
                        unsigned p=y*n+x+i;
                        require(d->data_out[i]==C[p],"INT32 mismatch");
                        if(d->out_ready){
                            require(!seen[p],"duplicate output");
                            seen[p]=1; ++checked;
                        }
                    }
                }
                if(d->out_ready) ++writes; else ++waits;
            }
            tick(); ++cycles;
        }
        require(!d->busy && checked==m*n,"missing output");
        cout<<id<<','<<cycles<<','<<reads<<','<<writes<<','<<splits<<','<<waits<<','<<checked<<'\n';
        if(trace){trace->close(); delete trace; trace=nullptr;}
    }
    require(f.eof(),"file error");
    d->final(); delete d;
}
