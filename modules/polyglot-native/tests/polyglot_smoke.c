#include "ivhs_polyglot.h"
#include <stdio.h>
#if defined(IVHS_POLYGLOT_BUILD_PLUGIN)
#include <limits.h>
static ivhs_status multiply(void *state,const ivhs_value *a,size_t n,ivhs_value *out,ivhs_error *e)
{
 (void)state; (void)e;
 if (n!=2 || a[0].kind!=IVHS_VALUE_I64 || a[1].kind!=IVHS_VALUE_I64) return IVHS_STATUS_INVALID_ARGUMENT;
 {
  int64_t x=a[0].as.i64,y=a[1].as.i64;
  if ((x>0&&y>0&&x>INT64_MAX/y)||(x>0&&y<0&&y<INT64_MIN/x)||
      (x<0&&y>0&&x<INT64_MIN/y)||(x<0&&y<0&&x<INT64_MAX/y)) return IVHS_STATUS_MODULE_FAILURE;
  out->kind=IVHS_VALUE_I64; out->flags=0; out->as.i64=x*y;
 }
 return IVHS_STATUS_OK;
}
static const ivhs_function functions[]={{"multiply",2,2,multiply}};
static const ivhs_module module={IVHS_POLYGLOT_MODULE_MAGIC,IVHS_POLYGLOT_ABI_VERSION,
 (uint32_t)sizeof(ivhs_module),0,"ivhs.example.math",NULL,1,functions,NULL};
IVHS_PLUGIN_EXPORT const ivhs_module *ivhs_polyglot_plugin_v1(void) { return &module; }
#else
static ivhs_status add(void *state,const ivhs_value *a,size_t n,ivhs_value *out,ivhs_error *e)
{
 (void)state; (void)e;
 if (n!=2 || a[0].kind!=IVHS_VALUE_I64 || a[1].kind!=IVHS_VALUE_I64) return IVHS_STATUS_INVALID_ARGUMENT;
 out->kind=IVHS_VALUE_I64; out->flags=0; out->as.i64=a[0].as.i64+a[1].as.i64;
 return IVHS_STATUS_OK;
}
static const ivhs_function functions[]={{"add",2,2,add}};
static const ivhs_module module={IVHS_POLYGLOT_MODULE_MAGIC,IVHS_POLYGLOT_ABI_VERSION,
 (uint32_t)sizeof(ivhs_module),0,"ivhs.test.math",NULL,1,functions,NULL};
int main(int argc,char **argv)
{
 ivhs_error error; ivhs_context *ctx; ivhs_value args[2],out; ivhs_status status;
 if (argc!=2) return 2;
 ctx=ivhs_context_create(&error); if (!ctx) return 3;
 status=ivhs_register_module(ctx,&module,&error);
 args[0].kind=IVHS_VALUE_I64; args[0].flags=0; args[0].as.i64=19;
 args[1].kind=IVHS_VALUE_I64; args[1].flags=0; args[1].as.i64=23;
 if (status!=IVHS_STATUS_OK || ivhs_call(ctx,"ivhs.test.math","add",args,2,&out,&error)!=IVHS_STATUS_OK || out.as.i64!=42) return 4;
 if (ivhs_load_module(ctx,argv[1],&error)!=IVHS_STATUS_OK) return 5;
 if (ivhs_call(ctx,"ivhs.example.math","multiply",args,2,&out,&error)!=IVHS_STATUS_OK || out.as.i64!=437) return 6;
 if (ivhs_call(ctx,"ivhs.example.math","multiply",args,1,&out,&error)!=IVHS_STATUS_ARITY_MISMATCH) return 7;
 if (ivhs_unload_module(ctx,"ivhs.example.math",&error)!=IVHS_STATUS_OK) return 8;
 ivhs_context_destroy(ctx); puts("polyglot-native: all tests passed"); return 0;
}
#endif
