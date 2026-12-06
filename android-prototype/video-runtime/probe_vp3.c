/* Genuine public FFmpeg API decode probe; no engine/game implementation. */
#include <libavcodec/avcodec.h>
#include <libavutil/frame.h>
#include <libavutil/pixfmt.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
static AVCodecContext *ctx;
static AVFrame *frame;
static AVPacket *packet;
int fo2_probe_abi(int *out) {
    out[0]=avcodec_version(); out[1]=avutil_version();
    out[2]=offsetof(AVCodecContext,codec_tag);
    out[3]=offsetof(AVPacket,data);out[4]=offsetof(AVPacket,size);
    out[5]=offsetof(AVFrame,data);out[6]=offsetof(AVFrame,linesize);
    out[7]=offsetof(AVFrame,extended_data);out[8]=offsetof(AVFrame,width);
    out[9]=offsetof(AVFrame,height);out[10]=offsetof(AVFrame,nb_samples);out[11]=offsetof(AVFrame,format);
    out[12]=AV_PIX_FMT_YUV420P;out[13]=AV_PIX_FMT_YUVJ420P;out[14]=AV_INPUT_BUFFER_PADDING_SIZE;
    return 15;
}
int fo2_probe_open(int width,int height) {
    const AVCodec *codec=avcodec_find_decoder_by_name("vp3"); if(!codec)return -1;
    ctx=avcodec_alloc_context3(codec);frame=av_frame_alloc();packet=av_packet_alloc();
    if(!ctx||!frame||!packet)return -2;
    ctx->width=width;ctx->height=height;ctx->codec_tag=MKTAG('V','P','3','1');ctx->thread_count=1;
    return avcodec_open2(ctx,codec,0);
}
int fo2_probe_decode(const uint8_t *data,int size,uint8_t *out,int capacity) {
    av_packet_unref(packet);int r=av_new_packet(packet,size);if(r<0)return r;
    memcpy(packet->data,data,size);r=avcodec_send_packet(ctx,packet);av_packet_unref(packet);if(r<0)return r;
    r=avcodec_receive_frame(ctx,frame);if(r<0)return r;
    if(frame->format!=AV_PIX_FMT_YUV420P)return -3;
    int n=frame->width*frame->height*3/2;if(capacity<n)return -4;
    for(int p=0;p<3;p++){
        int w=frame->width>>(p!=0),h=frame->height>>(p!=0);
        for(int y=0;y<h;y++){memcpy(out,frame->data[p]+y*frame->linesize[p],w);out+=w;}
    }
    av_frame_unref(frame);return n;
}
void fo2_probe_close(void){av_packet_free(&packet);av_frame_free(&frame);avcodec_free_context(&ctx);}
