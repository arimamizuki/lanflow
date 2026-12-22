/* EXPERIMENT ONLY. Not included by llvm_runtime.c or selected by the driver.
   Private linear chains, one frame/endpoint owner; see step-domain.md.
   A caller must prove the entire closed graph, not just its relay stage. */
#ifndef LF_STEP_DOMAIN_H
#define LF_STEP_DOMAIN_H
#include "../lf_boot.h"

typedef int32_t (*LfStepFn)(int32_t *frame,int32_t event,int32_t value);
enum { LD_POLL,LD_RECEIVED,LD_SENT,LD_CLOSED };
enum { LD_RECV,LD_SEND,LD_CLOSE,LD_DONE,LD_INITIAL };
enum { LD_RAN, LD_UNSUPPORTED, LD_STALLED, LD_BAD_STEP, LD_FATAL_SEND, LD_NO_MEMORY };
enum { LD_OBSERVABLE=1, LD_CANCEL=2, LD_SELECT=4, LD_ESCAPES=8, LD_MAY_BLOCK=16 };
typedef struct {
    LfStepFn step; int32_t *frame; /* prefix [2] carries pending send */
    unsigned disallowed; /* rejection bits, NOT a compiler proof */
    int caught_send;     /* matches the original try-send vs fatal send */
} LfStepDesc;
typedef struct {
    int32_t *v; int cap,rd,wr,count,closed;
    const char *cause;
} LfStepEdge;
typedef struct {
    int action,parked,next,finished;
    const char *error;
} LfStepState;
typedef struct {
    const LfStepDesc *desc; LfStepState *s; LfStepEdge *e;
    int n,first,last,live;
} LfStepDomain;
typedef struct { int status; const char *error; } LfStepResult;

static inline void ld_enqueue(LfStepDomain *d,int i) {
    d->s[i].next=-1;
    if(d->last<0)d->first=i;else d->s[d->last].next=i;
    d->last=i;
}
static inline void ld_wake(LfStepDomain *d,int i,int action) {
    LfStepState *s=&d->s[i];
    if(s->parked && s->action==action){s->parked=0;ld_enqueue(d,i);}
}
static inline void ld_close(LfStepDomain *d,int edge,const char *cause) {
    LfStepEdge *q=&d->e[edge];q->closed=1;
    if(!q->cause)q->cause=cause;
    ld_wake(d,edge,LD_SEND);ld_wake(d,edge+1,LD_RECV);
}
static inline void ld_finish(LfStepDomain *d,int i) {
    LfStepState *s=&d->s[i];
    s->finished=1;d->live--;
    if(s->error && i>0)ld_close(d,i-1,s->error);
    if(i+1<d->n)ld_close(d,i,NULL);
}
/* Restore the caller's TLS even if a callback produces a failure. No
   callback may suspend, spawn, inspect thread identity, or call into
   arbitrary code. Only the domain's caller decides whether to propagate. */
static inline void ld_event(LfStepDomain *d,int i,int event,int32_t v) {
    const char *caller=b_error;
    LfStepState *s=&d->s[i];b_error=s->error;
    s->action=d->desc[i].step(d->desc[i].frame,event,v);
    s->error=b_error;b_error=caller;
}
static inline LfStepResult ld_run(const LfStepDesc *desc,int n,const int *caps,int quantum) {
    LfStepResult r={LD_UNSUPPORTED,NULL};
    if(n<2 || !desc || !caps || quantum<1)return r;
    for(int i=0;i<n;i++){
        if(!desc[i].step || !desc[i].frame || desc[i].disallowed)return r;
        if(i+1<n && caps[i]<=0)return r;
        /* Catch identical frame pointers before calling any stage. A proof
           still has to rule out partial overlap and aliases into the frame. */
        for(int j=0;j<i;j++)if(desc[j].frame==desc[i].frame)return r;
    }
    LfStepDomain d={desc,NULL,NULL,n,-1,-1,n};
    d.s=calloc((size_t)n,sizeof(*d.s));d.e=calloc((size_t)n-1,sizeof(*d.e));
    r.status=LD_NO_MEMORY;
    if(!d.s || !d.e)goto out;
    /* No callbacks or fallback-visible side effects before allocation ends. */
    for(int i=0;i<n-1;i++){
        d.e[i].cap=caps[i];d.e[i].v=calloc((size_t)caps[i],sizeof(*d.e[i].v));
        if(!d.e[i].v)goto out;
    }
    for(int i=0;i<n;i++){d.s[i].action=LD_INITIAL;ld_enqueue(&d,i);}
    while(d.live){
        if(d.first<0){r.status=LD_STALLED;goto out;}
        int i=d.first;LfStepState *s=&d.s[i];
        d.first=s->next;if(d.first<0)d.last=-1;
        if(s->action==LD_INITIAL)ld_event(&d,i,LD_POLL,0);
        for(int budget=0;;){
            if(s->error || s->action==LD_DONE){ld_finish(&d,i);break;}
            if(budget==quantum){ld_enqueue(&d,i);break;}
            budget++;
            if(s->action==LD_RECV && i>0){
                LfStepEdge *q=&d.e[i-1];int32_t v=0;
                if(q->count){
                    v=q->v[q->rd];q->rd=q->rd+1==q->cap?0:q->rd+1;
                    q->count--;ld_wake(&d,i-1,LD_SEND);
                }else if(!q->closed){s->parked=1;break;}
                ld_event(&d,i,LD_RECEIVED,v);
            }else if(s->action==LD_SEND && i<n-1){
                LfStepEdge *q=&d.e[i];
                if(q->closed){
                    s->error=q->cause?q->cause:"send on closed channel";
                    if(!desc[i].caught_send){r=(LfStepResult){LD_FATAL_SEND,s->error};goto out;}
                    /* Failed send is NOT acknowledged. */
                    ld_finish(&d,i);break;
                }
                if(q->count==q->cap){s->parked=1;break;}
                q->v[q->wr]=desc[i].frame[2];q->wr=q->wr+1==q->cap?0:q->wr+1;
                q->count++;ld_wake(&d,i+1,LD_RECV);
                ld_event(&d,i,LD_SENT,0);
            }else if(s->action==LD_CLOSE && i<n-1){
                ld_close(&d,i,NULL);ld_event(&d,i,LD_CLOSED,0);
            }else {r.status=LD_BAD_STEP;goto out;}
        }
    }
    r.status=LD_RAN;
    /* Join order, NOT discovery order, determines the propagated cause. */
    for(int i=0;i<n;i++)if(d.s[i].error){r.error=d.s[i].error;break;}
out:
    if(d.e)for(int i=0;i<n-1;i++)free(d.e[i].v);
    free(d.e);free(d.s);return r;
}
#endif
