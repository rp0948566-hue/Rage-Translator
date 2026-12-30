// Local pipe-only resident recognizer. No network listener; no text history.
// Parent enforces integrity and deadlines; process exit invalidates outstanding requests.
#include "whisper.h"
#ifdef RAGE_ASR_CUDA
#include "ggml-backend.h"
#endif
#include <array>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>
#include <memory>
static bool read_exact(void* p,size_t n){return std::fread(p,1,n,stdin)==n;}
static bool write_exact(const void* p,size_t n){return std::fwrite(p,1,n,stdout)==n;}
static uint32_t le32(const unsigned char* p){return uint32_t(p[0])|(uint32_t(p[1])<<8)|(uint32_t(p[2])<<16)|(uint32_t(p[3])<<24);}
static bool reply(unsigned char status,const std::string& s){
    if(s.size()>65535)return false;
    uint32_t n=uint32_t(s.size());
    unsigned char h[5]={status,(unsigned char)n,(unsigned char)(n>>8),(unsigned char)(n>>16),(unsigned char)(n>>24)};
    return write_exact(h,sizeof(h))&&write_exact(s.data(),s.size())&&std::fflush(stdout)==0;
}
int main(int argc,char** argv){
    if(argc!=3)return 2;
    auto cp=whisper_context_default_params();
#ifdef RAGE_ASR_CUDA
    // Fail instead of silently enabling a CPU-only configuration on absent NVIDIA hardware.
    if(!ggml_backend_dev_by_type(GGML_BACKEND_DEVICE_TYPE_GPU))return 11;
    cp.use_gpu=true;
#else
    cp.use_gpu=false;
#endif
    std::unique_ptr<whisper_context,decltype(&whisper_free)> ctx(whisper_init_from_file_with_params_no_state(argv[1],cp),whisper_free);
    if(!ctx)return 3;
    auto vp=whisper_vad_default_context_params();vp.n_threads=2;vp.use_gpu=false;
    std::unique_ptr<whisper_vad_context,decltype(&whisper_vad_free)> vad(whisper_vad_init_from_file_with_params(argv[2],vp),whisper_vad_free);
    if(!vad)return 12;
    if(!reply(0,"RTASR2"))return 4;
    for(;;){
        unsigned char h[5];
        if(!read_exact(h,5))return std::feof(stdin)?0:5;
        uint32_t n=le32(h+1);
        if(h[0]>2||n<2||n>800000||n%2)return 6;
        std::vector<unsigned char> raw(n);
        if(!read_exact(raw.data(),n))return 7;
        std::vector<float> pcm(n/2);
        for(uint32_t i=0;i<n/2;i++){
            int32_t v=int32_t(raw[2*i])|(int32_t(raw[2*i+1])<<8);
            if(v>=32768)v-=65536;
            pcm[i]=float(v)/32768.f;
        }
        // Voice activity is a gate, not a destructive audio crop. Retain the
        // complete utterance including pauses and final words for recognition.
        auto vparams=whisper_vad_default_params();
        std::unique_ptr<whisper_vad_segments,decltype(&whisper_vad_free_segments)> segments(
            whisper_vad_segments_from_samples(vad.get(),vparams,pcm.data(),int(pcm.size())),whisper_vad_free_segments);
        if(!segments){if(!reply(1,"Voice activity inference failed"))return 13;continue;}
        if(whisper_vad_segments_n_segments(segments.get())==0){if(!reply(2,""))return 14;continue;}
        auto p=whisper_full_default_params(WHISPER_SAMPLING_GREEDY);
        p.n_threads=4;p.language=h[0]==0?"en":h[0]==1?"hi":"auto";
        p.no_context=true;p.no_timestamps=true;p.print_timestamps=false;
        p.print_progress=false;p.print_realtime=false;p.greedy.best_of=1;p.beam_search.beam_size=1;
        // New decode state per independent utterance; model weights remain resident.
        std::unique_ptr<whisper_state,decltype(&whisper_free_state)> state(whisper_init_state(ctx.get()),whisper_free_state);
        if(!state||whisper_full_with_state(ctx.get(),state.get(),p,pcm.data(),int(pcm.size()))!=0){
            if(!reply(1,"Decode failed"))return 8;
            continue;
        }
        std::string text;
        int nsegments=whisper_full_n_segments_from_state(state.get());
        for(int i=0;i<nsegments;i++){
            const char* segment=whisper_full_get_segment_text_from_state(state.get(),i);
            if(segment)text+=segment;
            if(text.size()>65535)return 9;
        }
        if(!reply(0,text))return 10;
    }
}
