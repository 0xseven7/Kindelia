// Deterministic stale-job test: a slow, valid nonce for a superseded turn.
#define main upstream_main
#include "../clang/kindelia.c"
#undef main
int main(int argc,char** argv){
 if(argc!=3)return 2;
 setenv("KINDELIA_GPU_WORKER",argv[1],1);setenv("GPU_TEST_MARKER",argv[2],1);
 Job job={0};pthread_mutex_init(&job.lock,NULL);if(pipe(job.wake))return 3;
 job.core=(Hash){0};job.diff=(Diff){1024,-10};job.turn=1;
 pthread_t miner;pthread_create(&miner,NULL,job_mine,&job);
 for(int i=0;i<1000&&access(argv[2],F_OK);i++)usleep(1000);
 if(access(argv[2],F_OK))return 4;
 pthread_mutex_lock(&job.lock);job.turn=2;pthread_mutex_unlock(&job.lock);
 pthread_join(miner,NULL);
 if(job.done){fprintf(stderr,"stale result accepted\n");return 5;}
 puts("stale candidate discarded; failed worker stops without a result");return 0;
}
