#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause-Patent
# Exercise the actual per-slot response validator with an interleaved diagnostic publication.
import os, pathlib, shutil, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parents[1]
src=(root/'RootCommands.h').read_text()
start=src.index('static IOReturn hostScsiAwait ('); end=src.index('static IOReturn hostScsiDir (',start)
actual=src[start:end]
harness=r'''#include <stdint.h>
#include <cassert>
using IOReturn=uint32_t;
constexpr IOReturn kIOReturnSuccess=0,kIOReturnNotReady=1;
constexpr unsigned kRspOffset=32;
struct UfsSlot {uint8_t *ucd;unsigned entry;};
struct DisturbedResidual { uint32_t other=0; DisturbedResidual &operator=(uint32_t){return *this;} operator uint32_t() const{return other;} };
static struct {uint32_t scsi=0,sense=0,result=0;DisturbedResidual residual;} gRootDiagnostic;
static IOReturn hostAwait(const UfsSlot&, uint32_t,uint64_t,uint32_t*,const void*,unsigned){return 0;}
static IOReturn hostResponseHeader(const UfsSlot&,unsigned,uint8_t,uint8_t){return 0;}
static IOReturn hostProtocolError(unsigned n){return 100+n;}
static uint32_t loadBe32(const uint8_t *p){return uint32_t(p[0])<<24|uint32_t(p[1])<<16|uint32_t(p[2])<<8|p[3];}
''' + actual + r'''
int main(){
 uint8_t mem[128]={};UfsSlot slot{mem,0};uint32_t scsi=0;
 for(unsigned residual: {0u,1u,4096u,0xffffffffu})for(unsigned other:{0u,1u,4096u,0xffffffffu})for(unsigned flags:{0u,0x20u,0x40u,0x60u}){
  uint8_t *r=mem+kRspOffset;r[1]=flags;r[12]=residual>>24;r[13]=residual>>16;r[14]=residual>>8;r[15]=residual;
  gRootDiagnostic.residual.other=other; // another slot updates the global after this slot publishes diagnostics
  assert(hostScsiAwait(slot,0,4096,0,&scsi)==((residual||flags)?106u:0u));
 }
}
'''
harness=harness.replace("#include <cassert>","#include <cassert>\n#include <initializer_list>")
with tempfile.TemporaryDirectory() as tmp:
    src=pathlib.Path(tmp)/'residual.cpp'; exe=pathlib.Path(tmp)/'residual'; src.write_text(harness)
    cc=os.environ.get('CXX') or shutil.which('clang++-20') or shutil.which('clang++')
    subprocess.run([cc,'-std=c++17','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(src),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
print('PASS: 64 combinations of slot residual, another slot diagnostic, transfer flags')
