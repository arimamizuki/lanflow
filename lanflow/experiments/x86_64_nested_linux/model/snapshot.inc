/* Optional generic opaque 2048-word state plus ordinary physical buffer storage.
   No guest instruction, register or device fields in this file. Little-endian
   Windows, local trusted checkpoints; cannot be used across a different model
   layout. Read/write faults are not converted into a guest success. */
static uint64_t slots[2048];
uint64_t hb_readslot(int32_t i){if(i<0||i>=2048)abort();return slots[i];}
void hb_writeslot(int32_t i,uint64_t v){if(i<0||i>=2048)abort();slots[i]=v;}
int32_t hb_snap(int32_t mode){
 const char *p=getenv(mode?"LANFLOW_SNAP_WRITE":"LANFLOW_SNAP_READ");
 if(!p||!*p)return 0;
 FILE *f=fopen(p,mode?"wb":"rb");if(!f)return -1;
 uint64_t h=UINT64_C(0x3953464c58435242),found=0;
 uint32_t k,n=0,prev=0;int ok=1;
 if(mode){
  for(k=0;k<N;k++)n+=block[k]!=0;
  ok=fwrite(&h,8,1,f)==1 && fwrite(slots,sizeof slots,1,f)==1 && fwrite(&n,4,1,f)==1;
  for(k=0;k<N && ok;k++)if(block[k])ok=fwrite(&k,4,1,f)==1&&fwrite(block[k],N,1,f)==1;
 }else{
  ok=fread(&found,8,1,f)==1&&found==h&&fread(slots,sizeof slots,1,f)==1&&fread(&n,4,1,f)==1&&n<=N;
  if(ok)for(k=0;k<N;k++){free(block[k]);block[k]=0;}
  for(uint32_t j=0;j<n && ok;j++){
   ok=fread(&k,4,1,f)==1 && k<N && (!j || k>prev);if(!ok)break;prev=k;
   block[k]=malloc(N);ok= block[k] && fread(block[k],N,1,f)==1;
  }
  if(ok)ok=fgetc(f)==EOF&&!ferror(f);
 } if(fclose(f))ok=0;return ok?1:-1;
}

