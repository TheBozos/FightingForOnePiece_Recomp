#include "ffop_port.h"

#include "ffop_functions.h"

#include "bozo/app/frame_pacer.h"
#include "bozo/ee/kernel.h"

#include <algorithm>
#include <cstdint>

namespace ffop::frame
{
    namespace
    {
        constexpr uint32_t kFrameWait = 0x0019E718u;
        constexpr uint32_t kMeterStart = 0x001A8410u;
        constexpr uint32_t kMeterEnd = 0x001A845Cu;

        // bozo:native kMeter
        constexpr uint32_t kMeter[] = {0x001A8410u, 0x001A845Cu};

        constexpr uint32_t kFramesPerSecond = 60;

        bozo::app::FramePacer g_pacer;
        uint64_t g_lastVblank = 0;

        void frameWait(uint8_t *rdram, R5900Context *ctx, Runtime *runtime)
        {
            ffop::draw2d::present();
            ffop::movies::frameEnd();
            ffop::cheats::frame(rdram);
            const uint64_t vblank = bozo::port::vblankCount(runtime);
            const uint64_t fields = std::clamp<uint64_t>(vblank - g_lastVblank, 1u, 4u);
            g_lastVblank = vblank;
            g_pacer.setCap(kFramesPerSecond / static_cast<uint32_t>(fields));
            g_pacer.setPaced(bozo::port::realTime(runtime));
            g_pacer.frameEnd();
            bozo::port::frameEnd(runtime, ctx);
            func_0x19e718(rdram, ctx, runtime);
        }
    }

    // The frame's load meter (0x1A83F8 at its start, 0x1A8440 at its end) reads T3, the kernel's H-blank counter.
    bool instruction(R5900Context *ctx, Runtime *runtime, uint32_t pc)
    {
        if (pc != kMeterStart && pc != kMeterEnd)
            return false;
        const uint64_t lines = bozo::port::now(runtime) / bozo::port::kernel(runtime).hblank();
        setRegU64(ctx, pc == kMeterStart ? 2 : 7, lines & 0xFFFFu);
        return true;
    }

    void install(bozo::port::Registry &runtime)
    {
        runtime.registerFunction(kFrameWait, &frameWait);
        runtime.syncVCallbackAtVblank();
    }
}
