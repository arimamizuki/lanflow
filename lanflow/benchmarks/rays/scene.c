/* Shared C11/C++17 algorithm, with language-specific thread launch. */
#include <stdint.h>
#include <stdlib.h>
#ifdef __cplusplus
#include <thread>
extern "C" {
#elif defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <pthread.h>
#endif
void rt_begin(void);
void rt_ready(void);
double rt_sqrt(double);
void rt_put(int32_t,int32_t);
void rt_end(void);
#ifdef __cplusplus
}
#endif

typedef struct { double x0,y0,z0,x1,y1,z1,x,y,z; } Node;
static inline double smaller(double x,double y) { return x<y ? x : y; }
static inline double larger(double x,double y) { return x>y ? x : y; }
static Node leaf(double x,double y,double z) {
    Node n={x-.625,y-.625,z-.625,x+.625,y+.625,z+.625,x,y,z};
    return n;
}
static Node pair(Node a, Node b) {
    Node n={smaller(a.x0,b.x0),smaller(a.y0,b.y0),smaller(a.z0,b.z0),
            larger(a.x1,b.x1),larger(a.y1,b.y1),larger(a.z1,b.z1),0.,0.,0.};
    return n;
}
static void scene(Node *n) {
    n[7]=leaf(-2.25,-.75,4.5);n[8]=leaf(-2.25,.75,4.);
    n[9]=leaf(-.75,-.75,3.75);n[10]=leaf(-.75,.75,4.25);
    n[11]=leaf(.75,-.75,4.25);n[12]=leaf(.75,.75,3.75);
    n[13]=leaf(2.25,-.75,4.);n[14]=leaf(2.25,.75,4.5);
    for(int i=3;i<=6;++i)n[i]=pair(n[i*2+1],n[i*2+2]);
    n[1]=pair(n[3],n[4]);n[2]=pair(n[5],n[6]);n[0]=pair(n[1],n[2]);
}
static double nearest(const Node *nodes,int k,double dx,double dy,double limit) {
    const Node box=nodes[k];
    double ax=box.x0/dx,bx=box.x1/dx,ay=box.y0/dy,by=box.y1/dy;
    double enter=larger(box.z0,larger(smaller(ax,bx),smaller(ay,by)));
    double leave=smaller(box.z1,smaller(larger(ax,bx),larger(ay,by)));
    if(enter>leave || enter>limit)return limit;
    if(k<7){
        double hit=nearest(nodes,k*2+1,dx,dy,limit);
        return nearest(nodes,k*2+2,dx,dy,hit);
    }
    double a=dx*dx+dy*dy+1.;
    double b=box.x*dx+box.y*dy+box.z;
    double c=box.x*box.x+box.y*box.y+box.z*box.z-.390625;
    double disc=b*b-a*c;
    if(disc<0.)return limit;
    return smaller(limit,(b-rt_sqrt(disc))/a);
}
static uint32_t advance(uint32_t x) {
    x^=x<<13;x^=x>>17;x^=x<<5;
    return x;
}
typedef struct { const Node *nodes; int start,stop; } Stripe;
static void render(Stripe stripe) {
    for(int y=stripe.start;y<stripe.stop;y++)for(int x=0;x<160;x++) {
        int index=y*160+x;
        uint32_t state=(uint32_t)index+271829u;
        double shade=0.;
        for(int sample=0;sample<4;sample++){
            state=advance(state);
            double u=((state&65535u)+.5)/65536.;
            state=advance(state);
            double v=((state&65535u)+.5)/65536.;
            double dx=(x+u-80.)*.0105,dy=(50.-y-v)*.0105;
            double t=nearest(stripe.nodes,0,dx,dy,16.);
            shade+= t<16. ? 250.-(t-3.)*95. : 20.+12.*dy;
        }
        rt_put(index,(int32_t)(shade*.25));
    }
}
#ifndef __cplusplus
#ifdef _WIN32
static DWORD WINAPI worker(void *p) { render(*(Stripe *)p);return 0; }
#else
static void *worker(void *p) { render(*(Stripe *)p);return NULL; }
#endif
#endif
int main(int argc,char **argv){
    if(argc!=2)return 2;
    int lanes=atoi(argv[1]);
    if(lanes!=0 && lanes!=1 && lanes!=2 && lanes!=4 && lanes!=8)return 3;
    rt_begin();
    Node nodes[15];
    scene(nodes);
    rt_ready();
    if(lanes==0){
        Stripe all={nodes,0,100};
        render(all);
    }else{
        Stripe jobs[8];
#ifdef __cplusplus
        std::thread threads[8];
#elif defined(_WIN32)
        HANDLE threads[8];
#else
        pthread_t threads[8];
#endif
        for(int i=0;i<lanes;i++){
            Stripe job={nodes,100*i/lanes,100*(i+1)/lanes};
            jobs[i]=job;
#ifdef __cplusplus
            threads[i]=std::thread(render,jobs[i]);
#elif defined(_WIN32)
            threads[i]=CreateThread(NULL,0,worker,&jobs[i],0,NULL);
            if(!threads[i])abort();
#else
            if(pthread_create(&threads[i],NULL,worker,&jobs[i]))abort();
#endif
        }
        for(int i=0;i<lanes;i++){
#ifdef __cplusplus
            threads[i].join();
#elif defined(_WIN32)
            if(WaitForSingleObject(threads[i],INFINITE)!=WAIT_OBJECT_0 || !CloseHandle(threads[i]))abort();
#else
            if(pthread_join(threads[i],NULL))abort();
#endif
        }
    }
    rt_end();
    return 0;
}
