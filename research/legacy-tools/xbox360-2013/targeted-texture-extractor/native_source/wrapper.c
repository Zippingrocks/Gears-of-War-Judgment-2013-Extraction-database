typedef __SIZE_TYPE__ size_t;
typedef long long off_t;
#include "system.h"
#include "lzx.h"

#define EXPORT __declspec(dllexport)
#define CDECL __cdecl
#define ARENA_SIZE (1024u * 1024u)

static unsigned char g_arena[ARENA_SIZE];
static size_t g_arena_pos;

typedef struct {
    unsigned char *buf;
    size_t size;
    size_t pos;
    size_t frame_rest;
    int input;
    int overflow;
} memfile;

void *memcpy(void *dst, const void *src, size_t n) {
    unsigned char *d=(unsigned char*)dst;
    const unsigned char *s=(const unsigned char*)src;
    while(n--) *d++=*s++;
    return dst;
}
void *memset(void *dst, int c, size_t n) {
    unsigned char *d=(unsigned char*)dst;
    while(n--) *d++=(unsigned char)c;
    return dst;
}
void *memmove(void *dst, const void *src, size_t n) {
    unsigned char *d=(unsigned char*)dst;
    const unsigned char *s=(const unsigned char*)src;
    if(d<s){while(n--)*d++=*s++;}
    else if(d>s){d+=n;s+=n;while(n--)*--d=*--s;}
    return dst;
}

static int xm_read(struct mspack_file *f_, void *buffer, int bytes) {
    memfile *f=(memfile*)f_;
    size_t csize;
    if (!f || !f->input || bytes <= 0) return 0;
    if (f->frame_rest == 0) {
        if (f->pos >= f->size) return 0;
        if (f->buf[f->pos] == 0xFF) {
            if (f->size - f->pos < 5) return 0;
            csize=((size_t)f->buf[f->pos+3]<<8)|f->buf[f->pos+4];
            f->pos+=5;
        } else {
            if (f->size - f->pos < 2) return 0;
            csize=((size_t)f->buf[f->pos]<<8)|f->buf[f->pos+1];
            f->pos+=2;
        }
        if(csize > f->size-f->pos) csize=f->size-f->pos;
        f->frame_rest=csize;
        if(!csize) return 0;
    }
    if((size_t)bytes>f->frame_rest) bytes=(int)f->frame_rest;
    if((size_t)bytes>f->size-f->pos) bytes=(int)(f->size-f->pos);
    if(bytes<=0) return 0;
    memcpy(buffer,f->buf+f->pos,(size_t)bytes);
    f->pos+=(size_t)bytes;
    f->frame_rest-=(size_t)bytes;
    return bytes;
}
static int xm_write(struct mspack_file *f_, void *buffer, int bytes) {
    memfile *f=(memfile*)f_;
    if(!f || f->input || bytes<=0) return 0;
    if((size_t)bytes > f->size-f->pos){f->overflow=1;bytes=(int)(f->size-f->pos);}
    if(bytes<=0) return 0;
    memcpy(f->buf+f->pos,buffer,(size_t)bytes);
    f->pos+=(size_t)bytes;
    return bytes;
}
static void *xm_alloc(struct mspack_system *self, size_t bytes) {
    size_t p;
    (void)self;
    p=(g_arena_pos+15u)&~(size_t)15u;
    if(bytes>ARENA_SIZE-p) return NULL;
    g_arena_pos=p+bytes;
    memset(g_arena+p,0,bytes);
    return g_arena+p;
}
static void xm_free(void *ptr){(void)ptr;}
static void xm_copy(void *src,void *dst,size_t bytes){memcpy(dst,src,bytes);}
static struct mspack_system xm_system={NULL,NULL,xm_read,xm_write,NULL,NULL,NULL,xm_alloc,xm_free,xm_copy,NULL};

EXPORT int CDECL GOWJLZXDecompress(
    const unsigned char *src, unsigned int src_len,
    unsigned char *dst, unsigned int dst_len,
    unsigned int *written, unsigned int *consumed)
{
    memfile in;
    memfile out;
    struct lzxd_stream *lzx;
    int result;
    if(written) *written=0;
    if(consumed) *consumed=0;
    if(!src || !dst || !src_len || !dst_len) return 1;
    g_arena_pos=0;
    in.buf=(unsigned char*)src; in.size=src_len; in.pos=0; in.frame_rest=0; in.input=1; in.overflow=0;
    out.buf=dst; out.size=dst_len; out.pos=0; out.frame_rest=0; out.input=0; out.overflow=0;
    lzx=lzxd_init(&xm_system,(struct mspack_file*)&in,(struct mspack_file*)&out,17,0,256*1024,(off_t)dst_len,0);
    if(!lzx) return 100;
    result=lzxd_decompress(lzx,(off_t)dst_len);
    lzxd_free(lzx);
    if(written) *written=(unsigned int)out.pos;
    if(consumed) *consumed=(unsigned int)in.pos;
    if(out.overflow) return 101;
    if(result) return result;
    if(out.pos != dst_len) return 102;
    return 0;
}
