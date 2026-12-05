#include <cuda_runtime.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <chrono>
#include <stdexcept>
#include <intrin.h>
#include <string>
#include <cctype>
using u8=uint8_t; using u32=uint32_t; using u64=unsigned long long;
namespace cpu {
typedef struct {
  u8 byte[32];
} Hash;

// Constants
// ---------

static const u64 KECCAK_ROUND[24] = {
  0x0000000000000001, 0x0000000000008082, 0x800000000000808a,
  0x8000000080008000, 0x000000000000808b, 0x0000000080000001,
  0x8000000080008081, 0x8000000000008009, 0x000000000000008a,
  0x0000000000000088, 0x0000000080008009, 0x000000008000000a,
  0x000000008000808b, 0x800000000000008b, 0x8000000000008089,
  0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
  0x000000000000800a, 0x800000008000000a, 0x8000000080008081,
  0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
};

static const u32 KECCAK_TURN[24] = {
  1,  3,  6,  10, 15, 21, 28, 36, 45, 55, 2,  14,
  27, 41, 56, 8,  25, 43, 62, 18, 39, 61, 20, 44,
};

static const u32 KECCAK_LANE[24] = {
  10, 7,  11, 17, 18, 3, 5,  16, 8,  21, 24, 4,
  15, 23, 19, 13, 12, 2, 20, 14, 22, 9,  6,  1,
};

// Hash
// ----

static u64 keccak_roll(u64 x, u32 n) {
  return x << n | x >> (64 - n);
}

// Keccak-f[1600]: the permutation of the 25 lanes, 24 rounds of theta, rho
// and pi, chi, iota.
static void keccak(u64 lane[25]) {
  u64 c[5];
  for (u32 round = 0; round < 24; round++) {
    for (u32 x = 0; x < 5; x++) {
      c[x] = lane[x] ^ lane[x + 5] ^ lane[x + 10] ^ lane[x + 15] ^ lane[x + 20];
    }
    for (u32 x = 0; x < 5; x++) {
      u64 d = c[(x + 4) % 5] ^ keccak_roll(c[(x + 1) % 5], 1);
      for (u32 y = 0; y < 25; y += 5) {
        lane[y + x] ^= d;
      }
    }
    u64 t = lane[1];
    for (u32 i = 0; i < 24; i++) {
      u32 j = KECCAK_LANE[i];
      u64 u = lane[j];
      lane[j] = keccak_roll(t, KECCAK_TURN[i]);
      t = u;
    }
    for (u32 y = 0; y < 25; y += 5) {
      for (u32 x = 0; x < 5; x++) {
        c[x] = lane[y + x];
      }
      for (u32 x = 0; x < 5; x++) {
        lane[y + x] ^= ~c[(x + 1) % 5] & c[(x + 2) % 5];
      }
    }
    lane[0] ^= KECCAK_ROUND[round];
  }
}

// SHA3-256 of `size` bytes: absorbed 136 at a time, padded with 0x06 and
// 0x80, and the first 32 bytes of the state taken. The lanes are read as
// bytes, the low one first: so are they on arm64 and x86-64, the machines
// this client is built on.
static Hash hash_of(const u8* data, u64 size) {
  u64  lane[25] = {0};
  u8*  state    = (u8*)lane;
  Hash h;
  for (; size >= 136; data += 136, size -= 136) {
    for (u32 i = 0; i < 136; i++) {
      state[i] ^= data[i];
    }
    keccak(lane);
  }
  for (u32 i = 0; i < size; i++) {
    state[i] ^= data[i];
  }
  state[size] ^= 0x06;
  state[135]  ^= 0x80;
  keccak(lane);
  memcpy(h.byte, state, 32);
  return h;
}

// The hash of a hash and the number after it: 40 bytes.
static Hash hash_with(Hash h, u64 n) {
  u8 seed[40];
  memcpy(seed, h.byte, 32);
  for (u32 i = 0; i < 8; i++) {
    seed[32 + i] = (u8)(n >> 8 * i);
  }
  return hash_of(seed, 40);
}


}
namespace gpu {
typedef struct {
  u8 byte[32];
} Hash;

// Constants
// ---------

__device__ __constant__ const u64 KECCAK_ROUND[24] = {
  0x0000000000000001, 0x0000000000008082, 0x800000000000808a,
  0x8000000080008000, 0x000000000000808b, 0x0000000080000001,
  0x8000000080008081, 0x8000000000008009, 0x000000000000008a,
  0x0000000000000088, 0x0000000080008009, 0x000000008000000a,
  0x000000008000808b, 0x800000000000008b, 0x8000000000008089,
  0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
  0x000000000000800a, 0x800000008000000a, 0x8000000080008081,
  0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
};

__device__ __constant__ const u32 KECCAK_TURN[24] = {
  1,  3,  6,  10, 15, 21, 28, 36, 45, 55, 2,  14,
  27, 41, 56, 8,  25, 43, 62, 18, 39, 61, 20, 44,
};

__device__ __constant__ const u32 KECCAK_LANE[24] = {
  10, 7,  11, 17, 18, 3, 5,  16, 8,  21, 24, 4,
  15, 23, 19, 13, 12, 2, 20, 14, 22, 9,  6,  1,
};

// Hash
// ----

__device__ u64 keccak_roll(u64 x, u32 n) {
  return x << n | x >> (64 - n);
}

// Keccak-f[1600]: the permutation of the 25 lanes, 24 rounds of theta, rho
// and pi, chi, iota.
__device__ void keccak(u64 lane[25]) {
  u64 c[5];
  for (u32 round = 0; round < 24; round++) {
    for (u32 x = 0; x < 5; x++) {
      c[x] = lane[x] ^ lane[x + 5] ^ lane[x + 10] ^ lane[x + 15] ^ lane[x + 20];
    }
    for (u32 x = 0; x < 5; x++) {
      u64 d = c[(x + 4) % 5] ^ keccak_roll(c[(x + 1) % 5], 1);
      for (u32 y = 0; y < 25; y += 5) {
        lane[y + x] ^= d;
      }
    }
    u64 t = lane[1];
    for (u32 i = 0; i < 24; i++) {
      u32 j = KECCAK_LANE[i];
      u64 u = lane[j];
      lane[j] = keccak_roll(t, KECCAK_TURN[i]);
      t = u;
    }
    for (u32 y = 0; y < 25; y += 5) {
      for (u32 x = 0; x < 5; x++) {
        c[x] = lane[y + x];
      }
      for (u32 x = 0; x < 5; x++) {
        lane[y + x] ^= ~c[(x + 1) % 5] & c[(x + 2) % 5];
      }
    }
    lane[0] ^= KECCAK_ROUND[round];
  }
}

// SHA3-256 of `size` bytes: absorbed 136 at a time, padded with 0x06 and
// 0x80, and the first 32 bytes of the state taken. The lanes are read as
// bytes, the low one first: so are they on arm64 and x86-64, the machines
// this client is built on.
__device__ Hash hash_of(const u8* data, u64 size) {
  u64  lane[25] = {0};
  u8*  state    = (u8*)lane;
  Hash h;
  for (; size >= 136; data += 136, size -= 136) {
    for (u32 i = 0; i < 136; i++) {
      state[i] ^= data[i];
    }
    keccak(lane);
  }
  for (u32 i = 0; i < size; i++) {
    state[i] ^= data[i];
  }
  state[size] ^= 0x06;
  state[135]  ^= 0x80;
  keccak(lane);
  memcpy(h.byte, state, 32);
  return h;
}

// The hash of a hash and the number after it: 40 bytes.
__device__ Hash hash_with(Hash h, u64 n) {
  u8 seed[40];
  memcpy(seed, h.byte, 32);
  for (u32 i = 0; i < 8; i++) {
    seed[32 + i] = (u8)(n >> 8 * i);
  }
  return hash_of(seed, 40);
}


__device__ bool meets(Hash h,u64 m,long long e){
 if(e<0){ m=e<=-64?1:m>>(-e);if(!m)m=1; }
 long long bits=e>=0?256-e:256;u64 carry=0;
 for(int i=0;i<5;i++){
  u64 lo=carry;
  if(i<4){u64 x=0;for(int j=0;j<8;j++)x|=(u64)h.byte[i*8+j]<<(j*8);
   lo=x*m;u64 hi=__umul64hi(x,m);u64 sum=lo+carry;hi+=sum<lo;lo=sum;carry=hi;}
  long long low=64*i;
  if(bits<=low ? lo!=0 : bits<low+64 ? (lo>>(bits-low))!=0 : false)return false;
 }return true;
}
__global__ void scan(Hash core,u64 m,long long e,u64 start,u64 count,u64* answer,unsigned* found){
 for(u64 i=(u64)blockIdx.x*blockDim.x+threadIdx.x;i<count;i+=(u64)gridDim.x*blockDim.x){
  Hash h=hash_with(core,start+i);
  if(meets(h,m,e)&&atomicCAS(found,0u,1u)==0)*answer=start+i;
 }
}
__global__ void hashes(Hash core,u64 start,u64 count,Hash* out,unsigned char* ok,u64 m,long long e){
 u64 i=(u64)blockIdx.x*blockDim.x+threadIdx.x;if(i<count){out[i]=hash_with(core,start+i);ok[i]=meets(out[i],m,e);}
}
}
void ck(cudaError_t e){if(e!=cudaSuccess)throw std::runtime_error(cudaGetErrorString(e));}
void hex(const u8* p){for(int i=0;i<32;i++)printf("%02x",p[i]);}
int main(int argc,char** argv){try{
 if(argc!=8 || (strcmp(argv[1],"--scan")&&strcmp(argv[1],"--hashes"))){fprintf(stderr,"usage: miner --scan|--hashes CORE_HEX MANT EXPO START COUNT DEVICE\n");return 2;}
 if(strlen(argv[2])!=64)throw std::runtime_error("core must be 64 hex digits");
 gpu::Hash core;for(int i=0;i<32;i++){char a=argv[2][2*i],b=argv[2][2*i+1];if(!isxdigit(a)||!isxdigit(b))throw std::runtime_error("invalid core hex");unsigned v;sscanf(argv[2]+i*2,"%2x",&v);core.byte[i]=(u8)v;}
 u64 m=std::stoull(argv[3]);long long e=std::stoll(argv[4]);u64 start=std::stoull(argv[5]),count=std::stoull(argv[6]);
 if(!m||m>2047||e<-1024||e>1024||!count||count>(1ull<<24)||start>~0ull-(count-1))throw std::runtime_error("invalid difficulty or nonce range");
 ck(cudaSetDevice(std::stoi(argv[7])));cudaDeviceProp prop;ck(cudaGetDeviceProperties(&prop,std::stoi(argv[7])));
 auto t=std::chrono::steady_clock::now();
 if(!strcmp(argv[1],"--hashes")){
 if(count>4096)throw std::runtime_error("hash vectors capped at 4096");
 gpu::Hash *out;unsigned char *ok;ck(cudaMallocManaged(&out,count*sizeof(*out)));ck(cudaMallocManaged(&ok,count));
 gpu::hashes<<<(unsigned)((count+127)/128),128>>>(core,start,count,out,ok,m,e);ck(cudaGetLastError());ck(cudaDeviceSynchronize());
 for(u64 i=0;i<count;i++){printf("%llu ",start+i);hex(out[i].byte);printf(" %u\n",(unsigned)ok[i]);}cudaFree(out);cudaFree(ok);return 0;
 }
 u64* answer;unsigned* found;ck(cudaMallocManaged(&answer,sizeof(*answer)));ck(cudaMallocManaged(&found,sizeof(*found)));*found=0;*answer=0;
 gpu::scan<<<prop.multiProcessorCount*8,128>>>(core,m,e,start,count,answer,found);ck(cudaGetLastError());ck(cudaDeviceSynchronize());
 double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count();
 if(*found){cpu::Hash c;memcpy(c.byte,core.byte,32);auto check=cpu::hash_with(c,*answer);gpu::Hash* result;unsigned char* ok;ck(cudaMallocManaged(&result,sizeof(*result)));ck(cudaMallocManaged(&ok,1));
 gpu::hashes<<<1,1>>>(core,*answer,1,result,ok,m,e);ck(cudaGetLastError());ck(cudaDeviceSynchronize());
 if(memcmp(check.byte,result->byte,32)||!*ok)throw std::runtime_error("CPU hash verification failed");
 printf("%llu\n",*answer);cudaFree(result);cudaFree(ok);
 }else puts("none");
 fprintf(stderr,"device=%s hashes=%llu seconds=%.6f MHps=%.3f\n",prop.name,count,sec,count/sec/1e6);cudaFree(answer);cudaFree(found);return 0;
 }catch(const std::exception& e){fprintf(stderr,"error: %s\n",e.what());return 1;}}
